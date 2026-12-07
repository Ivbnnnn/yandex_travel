import type { Notification as Notif } from '../api/types'

// Бэк присылает тексты на английском («Booking … confirmed: Отель»): показываем по-русски по type
export function notifText(n: Notif): { title: string; body: string } {
  const i = n.message.indexOf(': ')
  const hotel = i >= 0 ? n.message.slice(i + 2) : ''
  if (n.type === 'booking_confirmation') return { title: 'Бронь подтверждена', body: hotel }
  if (n.type === 'booking_reminder') return { title: 'Заезд завтра', body: hotel }
  return { title: 'Уведомление', body: n.message }
}
