// Refreshes src/data/github-activity.json from the public contributions page
// before each build. No token needed. On any failure, or if the page does not
// parse into a full year, the saved file is left as it is.
import { readFile, writeFile } from 'node:fs/promises'

const FILE = new URL('../src/data/github-activity.json', import.meta.url)
const saved = JSON.parse(await readFile(FILE, 'utf8'))

export const parse = html => {
  const ids = new Map()
  for (const [cell] of html.matchAll(/<td\b[^>]*\bdata-date="[^"]*"[^>]*>/g)) {
    const date = cell.match(/data-date="(\d{4}-\d{2}-\d{2})"/)?.[1]
    const id = cell.match(/\bid="([^"]+)"/)?.[1]
    if (date && id) ids.set(id, date)
  }
  const counts = new Map()
  for (const [, id, text] of html.matchAll(/<tool-tip\b[^>]*\bfor="([^"]+)"[^>]*>([^<]*)</g)) {
    const found = text.trim().match(/^(\d[\d,]*|No) contributions?\b/)
    if (found && ids.has(id)) {
      counts.set(ids.get(id), found[1] === 'No' ? 0 : Number(found[1].replace(/,/g, '')))
    }
  }
  const dates = [...counts.keys()].sort()
  return { dates, days: dates.map(date => counts.get(date)) }
}

if (process.argv[1] === new URL(import.meta.url).pathname) {
  try {
    const response = await fetch(`https://github.com/users/${saved.login}/contributions`, {
      headers: { 'user-agent': 'site-build', 'x-requested-with': 'XMLHttpRequest' },
      signal: AbortSignal.timeout(15000)
    })
    if (!response.ok) throw new Error(`status ${response.status}`)
    const { dates, days } = parse(await response.text())
    if (days.length < 360 || days.length > 372) throw new Error(`parsed ${days.length} days`)
    const next = {
      login: saved.login,
      from: dates[0],
      to: dates[dates.length - 1],
      total: days.reduce((a, b) => a + b, 0),
      days
    }
    await writeFile(FILE, JSON.stringify(next))
    console.log(`github activity: ${next.total} contributions, ${next.from} to ${next.to}`)
  } catch (error) {
    console.warn(`github activity: kept saved data (${error.message})`)
  }
}
