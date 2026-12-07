"""Демо-отзывы: гости с завершёнными прошлыми бронями оставили отзывы на демо-отели.

Вызывается из seed.py. Ничего не делает, если демо-брони уже созданы (они помечены
request_hash="seed"), поэтому повторный запуск ничего не дублирует. Рейтинг отелей
считается по отзывам. Даты отзывов разные: растянуты примерно на десять месяцев назад.
"""

import secrets
from datetime import UTC, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from .seed_photos import HOTEL_ORDER, PHOTOS

GUESTS = [("Анна", "anna"), ("Иван", "ivan"), ("Мария", "maria")]

REVIEWS = [
    (5, "Очень понравилось: чисто, тихо, персонал вежливый. Номер точно как на фото."),
    (4, "Хорошее расположение, до центра легко добраться. Завтрак мог бы быть разнообразнее."),
    (5, "Останавливались на выходные, всё прошло отлично. Заселили без ожидания."),
    (3, "Номер аккуратный, но по вечерам слышно двор. За свои деньги в целом нормально."),
    (5, "Лофт просто супер, много света и места. Обязательно вернёмся."),
    (4, "Уютно и недорого. Приятная атмосфера, вежливый администратор."),
]


async def seed_reviews(uow, passwords, settings) -> None:
    if await uow.bookings.all(request_hash="seed"):
        return
    hotels = [
        h
        for h in await uow.hotels.all()
        if h.city in PHOTOS and h.name.split(" · ")[0] in HOTEL_ORDER
    ]
    if not hotels:
        return

    users = []
    for name, local in GUESTS:
        email = f"{local}@demo.example"
        user = await uow.users.by_email(email)
        if user is None:
            # входить под демо-гостями нельзя: пароль случайный и нигде не сохраняется
            user = await uow.users.add(
                email=email,
                name=name,
                password_hash=await passwords.hash(secrets.token_urlsafe(24)),
            )
        users.append(user)

    today = datetime.now(ZoneInfo(settings.TIMEZONE)).date()
    for n, hotel in enumerate(hotels):
        rooms = await uow.rooms.all(hotel_id=hotel.id)
        if not rooms:
            continue
        for j, user in enumerate(users):
            room = rooms[j % len(rooms)]
            rates = await uow.rates.all(room_id=room.id)
            if not rates:
                continue
            rate = rates[0]
            idx = n * 3 + j  # у каждого отзыва своя дата: от двух недель до десяти месяцев назад
            check_in = today - timedelta(days=15 + 11 * idx)
            booking = await uow.bookings.add(
                user_id=user.id,
                hotel_id=hotel.id,
                room_id=room.id,
                rate_id=rate.id,
                check_in=check_in,
                check_out=check_in + timedelta(days=2),
                guests_count=2,
                rooms_count=1,
                total_price=rate.price * 2,
                currency=rate.currency,
                status="confirmed",
                expires_at=datetime.now(UTC),
                idempotency_key=f"seed-review-{hotel.id}-{j}",
                request_hash="seed",
                snapshot={
                    "hotel_name": hotel.name,
                    "address": hotel.address,
                    "room_name": room.name,
                    "rate_name": rate.name,
                    "price_per_night": str(rate.price),
                    "cancellation_policy": rate.cancellation_policy,
                    "breakfast_included": rate.breakfast_included,
                    "conditions": rate.conditions,
                },
            )
            rating, text = REVIEWS[(n + j) % len(REVIEWS)]
            # отзыв написан через день-два после выезда, в разное время суток
            written = datetime.combine(
                booking.check_out + timedelta(days=1 + idx % 2),
                time(9 + idx % 10, 15 * (idx % 4)),
                tzinfo=UTC,
            )
            await uow.reviews.add(
                created_at=written,
                updated_at=written,
                user_id=user.id,
                hotel_id=hotel.id,
                booking_id=booking.id,
                rating=rating,
                text=text,
            )
        average = await uow.reviews.hotel_rating(hotel.id)
        if average is not None:
            hotel.rating = Decimal(str(average)).quantize(Decimal("0.1"))
