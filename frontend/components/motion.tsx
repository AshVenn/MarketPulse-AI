'use client'

import {animate, motion, useReducedMotion} from 'motion/react'
import {useEffect, useRef, useState} from 'react'

export function Reveal({children, className, delay = 0}: {children: React.ReactNode; className?: string; delay?: number}) {
  const reduced = useReducedMotion()
  return <motion.div className={className} initial={reduced ? false : {opacity:.55,y:7}}
    animate={{opacity:1,y:0}} transition={{duration:reduced ? 0 : .32,delay:reduced ? 0 : delay,ease:'easeOut'}}>{children}</motion.div>
}

export function AnimatedNumber({value, format}: {value:number; format:(value:number)=>string}) {
  const reduced = useReducedMotion()
  const [display,setDisplay] = useState(value)
  const current=useRef(value)
  useEffect(() => {
    if (reduced) {current.current=value;return}
    const animation = animate(current.current,value,{duration:.42,ease:'easeOut',onUpdate:next=>{current.current=next;setDisplay(next)}})
    return () => animation.stop()
  },[value,reduced])
  return <><span aria-hidden="true">{format(reduced ? value : display)}</span><span className="sr-only">{format(value)}</span></>
}
