import { describe, expect, it } from 'vitest'
import { transition } from '../src/task.js'

describe('task lifecycle', () => {
  it('finishes running work and refuses to reopen it', () => {
    expect(transition(transition('todo', 'start'), 'finish')).toBe('done')
    expect(() => transition('done', 'start')).toThrow(RangeError)
  })

  it('requires an explicit reset before redispatch', () => {
    const blocked = transition('running', 'block')
    expect(blocked).toBe('blocked')
    expect(() => transition(blocked, 'start')).toThrow(RangeError)
    expect(transition(transition(blocked, 'reset'), 'start')).toBe('running')
  })

  it('rejects invalid events and out-of-order actions', () => {
    for (const input of [null, 1, {}, 'finish', 'block', 'reset']) {
      expect(() => transition('todo', input)).toThrow(RangeError)
    }
  })
})
