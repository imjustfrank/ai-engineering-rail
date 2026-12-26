export type State = 'todo' | 'running' | 'blocked' | 'done'

export function transition(state: State, event: unknown): State {
  switch (event) {
    case 'start':
      if (state === 'todo') return 'running'
      break
    case 'block':
      if (state === 'running') return 'blocked'
      break
    case 'finish':
      if (state === 'running') return 'done'
      break
    case 'reset':
      if (state === 'blocked') return 'todo'
      break
  }
  throw new RangeError('Illegal task transition')
}
