// Теги отелей приходят с бэка латиницей (wifi, concierge…): показываем по-русски
export const TAG_LABELS: Record<string, string> = {
  wifi: 'Wi-Fi',
  desk: 'Рабочий стол',
  breakfast: 'Завтрак',
  concierge: 'Консьерж',
  parking: 'Парковка',
  pool: 'Бассейн',
  spa: 'Спа',
  gym: 'Фитнес-зал',
  restaurant: 'Ресторан',
  pets: 'С питомцами',
  bar: 'Бар',
  transfer: 'Трансфер из аэропорта',
  ac: 'Кондиционер',
  kids: 'Для детей',
  reception: 'Круглосуточная стойка',
  laundry: 'Прачечная',
}
export const tagLabel = (t: string) => TAG_LABELS[t] ?? t

// Чипы фильтра «Услуги и удобства» (Wi-Fi не включаем: он есть во всех отелях).
// Первые 8 видны сразу, остальные раскрываются кнопкой «Показать все».
export const FILTER_TAGS = [
  'breakfast', 'concierge', 'parking', 'pool', 'spa', 'gym', 'restaurant', 'pets',
  'bar', 'transfer', 'ac', 'kids', 'reception', 'laundry',
]
export const TAGS_VISIBLE = 8
