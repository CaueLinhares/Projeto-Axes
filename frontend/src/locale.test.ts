import { describe, expect, it } from 'vitest'
import { format } from './api'
describe('apresentação em português',()=>{
 it('formata valores decimais, negativos e contagens',()=>{
  expect(format(1234.56)).toBe('1.234,56')
  expect(format(-1234.56,'%')).toBe('-1.234,56%')
  expect(format(null)).toBe('Sem dados')
 })
})
