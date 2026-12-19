export function capitalize(text: string): string {
  if (text.length === 0) {
    return ''
  }
  return text.charAt(0).toUpperCase() + text.slice(1)
}

export function dedupeSpaces(text: string): string {
  return text.trim().replace(/\s+/g, ' ')
}
