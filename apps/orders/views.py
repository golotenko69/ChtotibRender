from django.contrib import messages
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from apps.core.emails import send_order_request_emails
from apps.products.models import Product

from .cart import MAX_ITEM_QUANTITY, Cart
from .forms import OrderRequestForm
from .models import OrderRequest, OrderRequestItem


def cart_detail(request):
    cart = Cart(request)
    if cart.reconcile():
        messages.warning(request, "Состав заявки изменён с учётом доступных остатков.")
    return render(request, "orders/cart.html", {"cart": cart})


@require_POST
def cart_add(request, product_id):
    product = get_object_or_404(Product.objects.active(), id=product_id)
    cart = Cart(request)
    current = cart.cart.get(str(product_id), {}).get("quantity", 0)
    quantity = parse_quantity(request)
    if quantity < 1 or current + quantity > min(product.stock, MAX_ITEM_QUANTITY):
        messages.error(request, f"Доступно для заявки до {min(product.stock, MAX_ITEM_QUANTITY)} шт. В корзине уже {current}.")
        return redirect("orders:cart_detail")
    cart.add(product=product, quantity=quantity)
    messages.success(request, f"«{product.name}» добавлен в заявку.")
    next_url = request.POST.get("next") or "orders:cart_detail"
    if url_has_allowed_host_and_scheme(next_url, {request.get_host()}, request.is_secure()):
        return redirect(next_url)
    return redirect("orders:cart_detail")


def parse_quantity(request):
    try:
        return int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        return 0


@require_POST
def cart_update(request, product_id):
    cart = Cart(request)
    quantity = parse_quantity(request)
    product = cart.products.get(str(product_id))
    if product and 1 <= quantity <= min(product.stock, MAX_ITEM_QUANTITY):
        cart.update(product_id, quantity)
    else:
        messages.error(request, "Проверьте количество и доступный остаток.")
    return redirect("orders:cart_detail")


@require_POST
def cart_remove(request, product_id):
    cart = Cart(request)
    cart.remove(product_id)
    messages.info(request, "Товар удален из заявки.")
    return redirect("orders:cart_detail")


def checkout(request):
    cart = Cart(request)
    if cart.reconcile():
        messages.warning(request, "Наличие изменилось. Проверьте обновлённую корзину.")
        return redirect("orders:cart_detail")
    if cart.is_empty():
        messages.warning(request, "Ваша заявка пуста. Добавьте товары из каталога.")
        return redirect("products:catalog")

    if request.method == "POST":
        form = OrderRequestForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                order_request = form.save(commit=False)
                order_request.save()
                items = list(cart)
                OrderRequestItem.objects.bulk_create([
                    OrderRequestItem(
                        request=order_request,
                        product=entry["product"],
                        product_name=entry["product"].name,
                        price=entry["product"].price,
                        quantity=entry["quantity"],
                    )
                    for entry in items
                ])
            cart.clear()
            send_order_request_emails(order_request)
            request.session["orders_confirmation"] = order_request.request_number
            return redirect("orders:success", request_number=order_request.request_number)
    else:
        form = OrderRequestForm()

    return render(request, "orders/checkout.html", {"form": form, "cart": cart})


def success(request, request_number):
    if request.session.get("orders_confirmation") != request_number:
        raise Http404
    order_request = get_object_or_404(OrderRequest, request_number=request_number)
    return render(request, "orders/success.html", {"object": order_request, "kind": "товары"})
