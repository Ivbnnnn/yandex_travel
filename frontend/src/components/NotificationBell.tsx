import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../api/client'
import { useNotifications } from '../api/hooks'
import { useAuth } from '../auth'
import { notifText } from '../lib/notifications'
import { Button, useToast } from '../ui'

const canNotify = () => typeof Notification !== 'undefined'

// Колокольчик: опрос каждые 30 с, всплывающее окно и (если разрешено) уведомление браузера
export function NotificationBell() {
  const { user } = useAuth()
  const toast = useToast()
  const qc = useQueryClient()
  const q = useNotifications()
  const [open, setOpen] = useState(false)
  const [perm, setPerm] = useState(canNotify() ? Notification.permission : 'denied')
  const box = useRef<HTMLDivElement>(null)
  const items = [...(q.data?.items ?? [])]
  const unread = items.filter((n) => !n.read_at)

  // новые уведомления: показываем только те, что появились после первой загрузки
  useEffect(() => {
    if (!q.data || !user) return
    const key = `notif-seen:${user.user_id}`
    const raw = localStorage.getItem(key)
    const seen = new Set<string>(raw ? JSON.parse(raw) : [])
    if (raw !== null) {
      q.data.items
        .filter((n) => !n.read_at && !seen.has(n.notification_id))
        .forEach((n) => {
          const { title, body } = notifText(n)
          toast(body ? `${title}: ${body}` : title)
          if (canNotify() && Notification.permission === 'granted') new Notification(title, { body })
        })
    }
    q.data.items.forEach((n) => seen.add(n.notification_id))
    localStorage.setItem(key, JSON.stringify([...seen]))
  }, [q.data, user])

  useEffect(() => {
    const close = (e: MouseEvent) => !box.current?.contains(e.target as Node) && setOpen(false)
    document.addEventListener('mousedown', close)
    return () => document.removeEventListener('mousedown', close)
  }, [])

  const readAll = useMutation({
    mutationFn: () => Promise.all(unread.map((n) => api(`/notifications/${n.notification_id}/read`, { method: 'PATCH' }))),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['notifications'] }),
  })

  if (!user) return null
  const latest = items.reverse().slice(0, 5)
  return (
    <div className="relative" ref={box}>
      <button
        aria-label={`Уведомления${unread.length ? `, непрочитанных: ${unread.length}` : ''}`}
        onClick={() => setOpen(!open)}
        className="relative grid size-10 cursor-pointer place-items-center rounded-full hover:bg-surface-2"
      >
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
          <path d="M18 8a6 6 0 1 0-12 0c0 7-3 9-3 9h18s-3-2-3-9" />
          <path d="M13.7 21a2 2 0 0 1-3.4 0" />
        </svg>
        {unread.length > 0 && (
          <span className="absolute -top-0.5 -right-0.5 grid min-w-5 place-items-center rounded-full bg-red-600 px-1 text-xs font-bold text-white">
            {unread.length > 9 ? '9+' : unread.length}
          </span>
        )}
      </button>
      {open && (
        <div className="absolute right-0 z-50 mt-2 w-80 rounded-2xl border border-line bg-white p-3 shadow-xl">
          <div className="mb-2 flex items-center justify-between px-1">
            <span className="font-bold">Уведомления</span>
            {unread.length > 0 && (
              <button className="cursor-pointer text-sm text-muted hover:text-ink" onClick={() => readAll.mutate()}>
                Прочитать все
              </button>
            )}
          </div>
          {latest.length === 0 && <p className="px-1 py-4 text-sm text-muted">Пока ничего нет.</p>}
          <div className="space-y-1">
            {latest.map((n) => {
              const { title, body } = notifText(n)
              return (
                <div key={n.notification_id} className={`rounded-xl px-3 py-2 ${n.read_at ? 'opacity-60' : 'bg-surface-2'}`}>
                  <div className="text-sm font-semibold">{title}</div>
                  {body && <div className="text-sm text-muted">{body}</div>}
                </div>
              )
            })}
          </div>
          {canNotify() && perm === 'default' && (
            <Button size="sm" variant="secondary" className="mt-3 w-full" onClick={() => Notification.requestPermission().then(setPerm)}>
              Включить уведомления браузера
            </Button>
          )}
          <Link to="/profile" onClick={() => setOpen(false)} className="mt-2 block px-1 text-sm text-muted underline-offset-2 hover:underline">
            Все уведомления
          </Link>
        </div>
      )}
    </div>
  )
}
