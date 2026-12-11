'use client'

import {ThemeProvider} from 'next-themes'
import {MotionConfig} from 'motion/react'
import {AnalysisProvider} from '@/components/analysis-scope'

export function Providers({children}: {children: React.ReactNode}) {
  return <ThemeProvider attribute="class" defaultTheme="system" enableSystem storageKey="marketpulse-theme">
    <MotionConfig reducedMotion="user"><AnalysisProvider>{children}</AnalysisProvider></MotionConfig>
  </ThemeProvider>
}
