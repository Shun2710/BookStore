import stripe

from .tasks import send_order_email
from django.conf import settings
from django.shortcuts import get_object_or_404, redirect, render
from django.http import JsonResponse
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Q
from django.db import transaction
from django.core.mail import send_mail
from django.urls import reverse, reverse_lazy
from django.core.cache import cache
from django.shortcuts import get_object_or_404
from django.views.generic import (
    ListView,
    DetailView,
    CreateView,
    UpdateView,
    DeleteView,
)

from .models import Book, Category, Order, OrderItem
from .forms import BookForm
from .cart import Cart
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .serializers import (
    BookSerializer,
    CartAddSerializer,
    CartItemSerializer,
    CategorySerializer,
    OrderSerializer,
)

from rest_framework.permissions import IsAuthenticated

from .permissions import IsAdminOrReadOnly


async def async_book_count(request):
    """Return the total number of books using an asynchronous database query."""
    book_count = await Book.objects.acount()

    return JsonResponse(
        {
            "book_count": book_count,
        }
    )


async def async_book_detail(request, book_id):
    """Return details of a single book using an asynchronous database query."""
    book = await Book.objects.aget(pk=book_id)

    return JsonResponse(
        {
            "id": book.id,
            "title": book.title,
            "author": book.author,
            "price": str(book.price),
            "stock": book.stock,
        }
    )


async def async_book_list(request):
    """Return all books as JSON using asynchronous queryset iteration."""
    books = []

    async for book in Book.objects.all().order_by("title"):
        books.append(
            {
                "id": book.id,
                "title": book.title,
                "author": book.author,
                "price": str(book.price),
                "stock": book.stock,
            }
        )

    return JsonResponse(
        {
            "books": books,
        }
    )


class BookListView(ListView):
    """Display a paginated list of books with search and category filtering."""

    model = Book
    template_name = "books/book_list.html"
    context_object_name = "books"
    paginate_by = 5
    ordering = ["title"]

    def get_queryset(self):
        queryset = Book.objects.all().order_by("title")

        search = self.request.GET.get("search")
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) | Q(author__icontains=search)
            )

        category = self.request.GET.get("category")
        if category:
            queryset = queryset.filter(category__slug=category)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        selected_category = self.request.GET.get("category", "")
        categories = Category.objects.all()

        context["category_options"] = [
            {
                "category": category,
                "selected": ("selected" if category.slug == selected_category else ""),
            }
            for category in categories
        ]

        return context


class BookDetailView(DetailView):
    """Display detailed information about a single book."""

    model = Book
    template_name = "books/book_detail.html"
    context_object_name = "book"

    def get_object(self, queryset=None):
        book_id = self.kwargs["pk"]
        cache_key = f"book_detail_{book_id}"

        book = cache.get(cache_key)

        if book is None:
            book = get_object_or_404(Book, pk=book_id)
            cache.set(cache_key, book, timeout=300)

        return book


class BookCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    """Allow staff users to create a new book."""

    model = Book
    form_class = BookForm
    template_name = "books/book_form.html"
    success_url = reverse_lazy("books:book_list")

    def test_func(self):
        return self.request.user.is_staff


class BookUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Allow staff users to update an existing book."""

    model = Book
    form_class = BookForm
    template_name = "books/book_form.html"
    success_url = reverse_lazy("books:book_list")

    def test_func(self):
        return self.request.user.is_staff


class BookDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """Allow staff users to delete an existing book."""

    model = Book
    template_name = "books/book_confirm_delete.html"

    def test_func(self):
        return self.request.user.is_staff

    success_url = reverse_lazy("books:book_list")


def cart_add(request, book_id):
    """Add the selected book to the shopping cart."""

    cart = Cart(request)
    book = Book.objects.get(id=book_id)
    cart.add(book=book)
    return redirect("books:cart_detail")


def cart_remove(request, book_id):
    """Remove the selected book from the shopping cart."""

    cart = Cart(request)
    book = Book.objects.get(id=book_id)
    cart.remove(book)
    return redirect("books:cart_detail")


def cart_clear(request):
    """Remove all books from the shopping cart."""

    cart = Cart(request)
    cart.clear()
    return redirect("books:cart_detail")


def create_checkout_session(request):
    """Create a Stripe Checkout Session for the books in the shopping cart."""

    stripe.api_key = settings.STRIPE_SECRET_KEY
    cart = Cart(request)

    if not cart.cart:
        return redirect("books:cart_detail")

    book_ids = cart.cart.keys()
    books = Book.objects.in_bulk(book_ids)

    line_items = []

    for book_id, item in cart.cart.items():
        book = books.get(int(book_id))

        if book is None:
            continue

        line_items.append(
            {
                "price_data": {
                    "currency": "eur",
                    "product_data": {
                        "name": book.title,
                    },
                    "unit_amount": int(book.price * 100),
                },
                "quantity": item["quantity"],
            }
        )

    session = stripe.checkout.Session.create(
        payment_method_types=["card"],
        line_items=line_items,
        mode="payment",
        success_url=request.build_absolute_uri(reverse("books:create_order")),
        cancel_url=request.build_absolute_uri(reverse("books:book_list")),
    )

    return redirect(session.url)


def create_order(request):
    """Create an order from the cart and send a confirmation email after commit."""

    cart = Cart(request)

    with transaction.atomic():
        order = Order.objects.create()

        for book_id, item in cart.cart.items():
            book = Book.objects.get(id=book_id)

            OrderItem.objects.create(
                order=order,
                book=book,
                quantity=item["quantity"],
                price=book.price,
            )

        transaction.on_commit(
            lambda: send_order_email.delay(
                subject="Order created",
                message=(f"Your order #{order.id} " "has been created successfully."),
                recipient_email=settings.DEFAULT_FROM_EMAIL,
            )
        )

    cart.clear()

    return redirect("books:book_list")

    send_mail(
        subject="Order created",
        message=f"Your order #{order.id} has been created successfully.",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[settings.DEFAULT_FROM_EMAIL],
        fail_silently=False,
    )

    return redirect("books:book_list")


def cart_detail(request):
    """Display cart items and calculate the total price."""
    from decimal import Decimal

    cart = Cart(request)
    books = Book.objects.in_bulk(cart.cart.keys())

    items = []
    total = Decimal("0.00")

    for book_id, item in cart.cart.items():
        book = books.get(int(book_id))

        if book is None:
            continue

        price = Decimal(item["price"])
        subtotal = price * item["quantity"]
        total += subtotal

        items.append(
            {
                "book": book,
                "quantity": item["quantity"],
                "price": price,
                "subtotal": subtotal,
            }
        )

    return render(
        request,
        "books/cart_detail.html",
        {"cart": cart, "items": items, "total": total},
    )


class CategoryViewSet(viewsets.ModelViewSet):
    """API endpoint for viewing and managing book categories."""

    queryset = Category.objects.all().order_by("name")
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnly]
    filterset_fields = ["name", "slug"]


class BookViewSet(viewsets.ModelViewSet):
    """API endpoint for viewing and managing books."""

    queryset = Book.objects.select_related("category").all().order_by("title")
    serializer_class = BookSerializer
    permission_classes = [IsAdminOrReadOnly]
    filterset_fields = ["author", "category", "stock"]


class OrderViewSet(viewsets.ModelViewSet):
    """API endpoint for viewing and managing orders."""

    queryset = (
        Order.objects.prefetch_related("items__book__category")
        .all()
        .order_by("-created_at")
    )
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["created_at"]


class CartViewSet(viewsets.ViewSet):
    """API endpoint for managing the session-based shopping cart."""

    permission_classes = [IsAuthenticated]

    def list(self, request):
        """Return all items currently stored in the cart."""
        cart = Cart(request)

        items = [
            {
                "book_id": int(book_id),
                "quantity": item["quantity"],
                "price": item["price"],
            }
            for book_id, item in cart.cart.items()
        ]

        serializer = CartItemSerializer(items, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["post"])
    def add(self, request):
        """Add a book to the shopping cart."""
        serializer = CartAddSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        book = get_object_or_404(
            Book,
            id=serializer.validated_data["book_id"],
        )

        cart = Cart(request)
        cart.add(
            book=book,
            quantity=serializer.validated_data["quantity"],
        )

        return Response(
            {"detail": "Book added to cart."},
            status=status.HTTP_200_OK,
        )

    @action(detail=False, methods=["post"])
    def remove(self, request):
        """Remove a book from the shopping cart."""
        serializer = CartAddSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        book = get_object_or_404(
            Book,
            id=serializer.validated_data["book_id"],
        )

        cart = Cart(request)
        cart.remove(book)

        return Response(
            {"detail": "Book removed from cart."},
            status=status.HTTP_200_OK,
        )

    @action(detail=False, methods=["post"])
    def clear(self, request):
        """Remove all books from the shopping cart."""
        cart = Cart(request)
        cart.clear()

        return Response(
            {"detail": "Cart cleared."},
            status=status.HTTP_200_OK,
        )
