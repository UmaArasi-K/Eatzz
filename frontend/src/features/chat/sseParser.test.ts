import { describe, expect, it } from 'vitest'
import { parseChatEvent } from './chatEvents'
import { createServerSentEventParser } from './sseParser'

describe('createServerSentEventParser', () => {
  it('returns every complete frame in a chunk', () => {
    const parseChunk = createServerSentEventParser()
    const frames = parseChunk('event: token\ndata: {"text":"Hi"}\n\nevent: done\ndata: {}\n\n')
    expect(frames).toEqual([
      { event: 'token', data: '{"text":"Hi"}' },
      { event: 'done', data: '{}' },
    ])
  })

  it('waits for a frame split across chunks, including CRLF endings', () => {
    const parseChunk = createServerSentEventParser()
    expect(parseChunk('event: tok')).toEqual([])
    expect(parseChunk('en\r\ndata: {"text":"a"}\r')).toEqual([])
    expect(parseChunk('\n\r\n')).toEqual([{ event: 'token', data: '{"text":"a"}' }])
  })

  it('joins multiple data lines and ignores comments', () => {
    const parseChunk = createServerSentEventParser()
    expect(parseChunk(': ping\n\ndata: one\ndata: two\n\n')).toEqual([{ event: 'message', data: 'one\ntwo' }])
  })
})

describe('parseChatEvent', () => {
  it('types a known event', () => {
    expect(parseChatEvent({ event: 'token', data: '{"text":"x"}' })).toEqual({ type: 'token', data: { text: 'x' } })
  })

  it('drops unknown events and invalid JSON', () => {
    expect(parseChatEvent({ event: 'mystery', data: '{}' })).toBeNull()
    expect(parseChatEvent({ event: 'token', data: '{oops' })).toBeNull()
  })
})
