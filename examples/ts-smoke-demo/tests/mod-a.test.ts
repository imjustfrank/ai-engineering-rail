import { describe, expect, it } from 'vitest'
import { capitalize, dedupeSpaces } from '../src/mod-a/text.js'

describe('mod-a text helpers', () => {
  describe('capitalize', () => {
    it('uppercases the first character and preserves the rest', () => {
      expect(capitalize('hello')).toBe('Hello')
      expect(capitalize('hello world')).toBe('Hello world')
      expect(capitalize('already')).toBe('Already')
    })

    it('handles empty strings and already capitalized text', () => {
      expect(capitalize('')).toBe('')
      expect(capitalize('Rail')).toBe('Rail')
    })
  })

  describe('dedupeSpaces', () => {
    it('collapses repeated whitespace into a single space and trims edges', () => {
      expect(dedupeSpaces('  hello   world  ')).toBe('hello world')
      expect(dedupeSpaces('a\t\t b\n  c')).toBe('a b c')
    })

    it('returns empty string for empty or whitespace-only input', () => {
      expect(dedupeSpaces('')).toBe('')
      expect(dedupeSpaces('   \t\n  ')).toBe('')
    })
  })
})
