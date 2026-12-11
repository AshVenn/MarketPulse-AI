'use client'

import Link from 'next/link'
import {usePathname} from 'next/navigation'
import {useEffect, useState} from 'react'
import {Bot, FileText, LayoutDashboard, Monitor, Moon, Network, Newspaper, Sun} from 'lucide-react'
import {motion} from 'motion/react'
import {useTheme} from 'next-themes'
import {request} from '@/lib/api'
import {Button} from '@/components/ui/button'
import {DropdownMenu, DropdownMenuContent, DropdownMenuRadioGroup, DropdownMenuRadioItem, DropdownMenuTrigger} from '@/components/ui/dropdown-menu'
import {Breadcrumb, BreadcrumbItem, BreadcrumbLink, BreadcrumbList, BreadcrumbPage, BreadcrumbSeparator} from '@/components/ui/breadcrumb'
import {Sidebar, SidebarContent, SidebarGroup, SidebarGroupContent, SidebarHeader, SidebarInset, SidebarMenu, SidebarMenuButton, SidebarMenuItem, SidebarProvider, SidebarTrigger, useSidebar} from '@/components/ui/sidebar'
import {Reveal} from '@/components/motion'
import {BrandLogo} from '@/components/brand'
import {AnalysisScopeControls, useAnalysisScope} from '@/components/analysis-scope'

const routes = [
  {href:'/', title:'Overview', icon:LayoutDashboard}, {href:'/news', title:'Market News', icon:Newspaper},
  {href:'/agent', title:'AI Agent', icon:Bot}, {href:'/reports', title:'Intelligence Reports', icon:FileText},
  {href:'/architecture', title:'Architecture', icon:Network},
]

function ThemeMenu() {
  const {theme,setTheme}=useTheme()
  return <DropdownMenu><DropdownMenuTrigger asChild><Button variant="ghost" size="icon" aria-label="Color theme">
    <Sun className="theme-sun" size={18}/><Moon className="theme-moon" size={18}/>
  </Button></DropdownMenuTrigger><DropdownMenuContent align="end">
    <DropdownMenuRadioGroup value={theme||'system'} onValueChange={setTheme}>
      <DropdownMenuRadioItem value="light"><Sun size={15}/> Light</DropdownMenuRadioItem>
      <DropdownMenuRadioItem value="dark"><Moon size={15}/> Dark</DropdownMenuRadioItem>
      <DropdownMenuRadioItem value="system"><Monitor size={15}/> System</DropdownMenuRadioItem>
    </DropdownMenuRadioGroup>
  </DropdownMenuContent></DropdownMenu>
}

function Workspace({children}: {children: React.ReactNode}) {
  const pathname = usePathname()
  const scope = useAnalysisScope()
  const {setOpenMobile}=useSidebar()
  const [connection, setConnection] = useState<'checking'|'connected'|'unavailable'>('checking')
  useEffect(() => {
    const controller = new AbortController()
    async function check() {
      try {
        const health = await request<{status:string}>('/health',{signal:controller.signal})
        if (!controller.signal.aborted) setConnection(health.status === 'ok' ? 'connected' : 'unavailable')
      } catch {
        if (!controller.signal.aborted) setConnection('unavailable')
      }
    }
    void check()
    const timer = window.setInterval(()=>{if(document.visibilityState==='visible') void check()},30_000)
    return () => {controller.abort();window.clearInterval(timer)}
  }, [])
  const connected = connection === 'connected'
  return <>
    <a href="#main-content" className="skip-link">Skip to content</a>
    <Sidebar collapsible="icon" className="workspace-sidebar">
      <SidebarHeader><Link href="/" className="brand" aria-label="MarketPulse AI home" onClick={()=>setOpenMobile(false)}>
        <BrandLogo/>
      </Link></SidebarHeader>
      <SidebarContent><SidebarGroup><SidebarGroupContent><nav aria-label="Main navigation"><SidebarMenu>
        {routes.map(({href,title,icon:Icon}) => <SidebarMenuItem key={href}>
          {pathname===href&&<motion.span className="nav-selection" layoutId="active-route" transition={{duration:.2}}/>}
          <SidebarMenuButton asChild isActive={pathname===href} tooltip={title}><Link href={href} aria-label={title} aria-current={pathname===href?'page':undefined} onClick={()=>setOpenMobile(false)}>
            <Icon size={17}/><span>{title}</span>
          </Link></SidebarMenuButton>
        </SidebarMenuItem>)}
      </SidebarMenu></nav></SidebarGroupContent></SidebarGroup></SidebarContent>
    </Sidebar>
    <SidebarInset className="main-wrap" id="main-content"><header className="topbar"><div className="header-route"><SidebarTrigger aria-label="Toggle navigation"/>
      <Breadcrumb><BreadcrumbList><BreadcrumbItem><BreadcrumbLink asChild><Link href="/">Workspace</Link></BreadcrumbLink></BreadcrumbItem>
        <BreadcrumbSeparator/><BreadcrumbItem><BreadcrumbPage>{routes.find(route=>route.href===pathname)?.title}</BreadcrumbPage></BreadcrumbItem></BreadcrumbList></Breadcrumb></div>
      <div className="header-actions"><span className="connection" role="status"><span className={connected?'signal good':'signal'}/>{connection==='checking'?'Checking connection':connected?'Local API connected':'Local API unavailable'}</span><ThemeMenu/></div>
    </header><div className="content">{pathname !== '/architecture' && <AnalysisScopeControls/>}
      <Reveal key={`${pathname}:${scope.key}`}>{children}</Reveal></div></SidebarInset>
  </>
}

export function Shell({children}: {children:React.ReactNode}) {
  return <SidebarProvider className="workspace" style={{'--sidebar-width':'14rem','--sidebar-width-icon':'3.45rem'} as React.CSSProperties}>
    <Workspace>{children}</Workspace>
  </SidebarProvider>
}
