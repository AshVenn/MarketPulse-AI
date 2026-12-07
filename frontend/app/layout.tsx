import type {Metadata} from 'next'
import {Suspense} from 'react'
import {Shell} from '@/components/shell'
import {Providers} from '@/components/providers'
import {GeistSans} from 'geist/font/sans'
import {GeistMono} from 'geist/font/mono'
import {WorkspaceSkeleton} from '@/components/loading'
import './globals.css'

export const metadata: Metadata = {
  applicationName: 'MarketPulse AI',
  title: 'MarketPulse AI — Financial Intelligence Platform',
  description: 'AI-powered financial intelligence through multi-source market monitoring, sentiment analysis and evidence-grounded financial reports.',
  icons: {
    icon: [
      {url:'/favicon.ico',sizes:'16x16 32x32',type:'image/x-icon'},
      {url:'/brand/icon-192.png',sizes:'192x192',type:'image/png'},
      {url:'/brand/icon-299.png',sizes:'299x299',type:'image/png'},
    ],
    apple: {url:'/brand/icon-180.png',sizes:'180x180',type:'image/png'},
  },
}

export default function RootLayout({children}: {children: React.ReactNode}) {
  return <html lang="en" suppressHydrationWarning><body className={`${GeistSans.variable} ${GeistMono.variable}`}><Providers><Shell><Suspense fallback={<WorkspaceSkeleton/>}>
    {children}
  </Suspense></Shell></Providers></body></html>
}
