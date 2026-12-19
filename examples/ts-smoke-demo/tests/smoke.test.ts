import { describe, expect, it } from 'vitest'
import { greet } from '../src/index.js'

describe('smoke baseline', () => {
  it('greets cleanly', () => {
    expect(greet('rail')).toBe('hello, rail')
  })
})
