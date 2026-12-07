import assert from 'node:assert/strict'
import test from 'node:test'
import {date, label, number, officialUrl, percent, period} from '../lib/presentation.ts'

test('unknown dates and missing scores remain distinct from dates and zero', () => {
  assert.equal(date(null), 'Unknown publication date')
  assert.equal(number(null), '—')
  assert.equal(number(0), '0.000')
  assert.equal(percent(null), '—')
  assert.equal(percent(0), '0%')
  assert.equal(percent(1), '100%')
  assert.equal(period('2026-10-19T18:04:43Z', '2026-12-03T18:04:43Z'), '19 Oct 2026 – 03 Dec 2026 UTC')
})

test('presentation keeps context and unscored records separate from neutral predictions', () => {
  assert.equal(label('context_only'), 'Context only')
  assert.equal(label('unscored'), 'Eligible · Not analyzed')
  assert.equal(label('neutral'), 'Neutral')
})

test('external evidence links permit only absolute HTTP or HTTPS URLs', () => {
  assert.equal(officialUrl('https://example.test/story'), 'https://example.test/story')
  assert.equal(officialUrl('javascript:alert(1)'), undefined)
  assert.equal(officialUrl('/untrusted-relative-url'), undefined)
})
