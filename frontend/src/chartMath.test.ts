import { describe, expect, it } from 'vitest'
import { barMinimum, barMaximum } from './chartMath'
describe('escala dos gráficos de barras',()=>{
 it('inclui zero sem cortar valores negativos ou acima da meta',()=>{
  expect(barMinimum(-40)).toBe(-40)
  expect(barMaximum(160)).toBe(160)
  expect(barMinimum(20)).toBe(0)
  expect(barMaximum(-20)).toBe(0)
 })
})
