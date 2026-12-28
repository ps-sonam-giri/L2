import { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { GraduationCap, Sparkles, Globe, Compass, ArrowRight, ShieldCheck } from 'lucide-react'

interface SplashScreenProps {
  onComplete?: () => void
  durationSeconds?: number
}

const LOADING_STEPS = [
  { text: 'Initializing EduPilot AI Multi-Agent Core Engine...', icon: Sparkles },
  { text: 'Loading universities, scholarships and your profile...', icon: Globe },
  { text: 'Syncing UGC & International Scholarship Registries...', icon: Compass },
  { text: 'Preparing Personalized AI Study Abroad Dashboard...', icon: ShieldCheck },
]

export default function SplashScreen({ onComplete, durationSeconds = 3 }: SplashScreenProps) {
  const [progress, setProgress] = useState(0)
  const [stepIndex, setStepIndex] = useState(0)
  const [isVisible, setIsVisible] = useState(true)

  useEffect(() => {
    const totalMs = durationSeconds * 1000
    const intervalMs = 50 // update every 50ms for smooth progress bar
    const stepIncrement = (intervalMs / totalMs) * 100

    const timer = setInterval(() => {
      setProgress((prev) => {
        const next = prev + stepIncrement
        if (next >= 100) {
          clearInterval(timer)
          setTimeout(() => {
            setIsVisible(false)
            if (onComplete) onComplete()
          }, 300)
          return 100
        }
        return next
      })
    }, intervalMs)

    return () => clearInterval(timer)
  }, [durationSeconds, onComplete])

  // Update step text based on progress
  useEffect(() => {
    if (progress < 25) setStepIndex(0)
    else if (progress < 55) setStepIndex(1)
    else if (progress < 85) setStepIndex(2)
    else setStepIndex(3)
  }, [progress])

  const handleSkip = () => {
    setProgress(100)
    setIsVisible(false)
    if (onComplete) onComplete()
  }

  if (!isVisible) return null

  const CurrentIcon = LOADING_STEPS[stepIndex].icon

  return (
    <AnimatePresence>
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0, scale: 1.05 }}
        transition={{ duration: 0.5 }}
        className="fixed inset-0 z-[9999] flex flex-col items-center justify-between p-6 sm:p-10 bg-slate-950 text-white overflow-hidden select-none"
      >
        {/* Ambient Gradient Orbs */}
        <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-brand-600/20 rounded-full blur-3xl animate-pulse pointer-events-none" />
        <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-purple-600/20 rounded-full blur-3xl animate-pulse pointer-events-none" style={{ animationDelay: '1.5s' }} />

        {/* Top Header */}
        <div className="w-full flex items-center justify-between max-w-5xl z-10">
          <div className="flex items-center gap-2">
            <span className="px-3 py-1 rounded-full bg-brand-500/10 border border-brand-500/30 text-brand-400 text-xs font-bold tracking-wider uppercase flex items-center gap-1.5 backdrop-blur-md">
              <Sparkles className="w-3.5 h-3.5 text-amber-400 animate-spin" style={{ animationDuration: '3s' }} />
              EduPilot AI 2.0
            </span>
          </div>

          <button
            onClick={handleSkip}
            className="px-3.5 py-1.5 rounded-xl bg-white/5 hover:bg-white/10 border border-white/10 text-xs font-semibold text-gray-300 hover:text-white transition-all flex items-center gap-1.5 backdrop-blur-md group"
          >
            <span>Skip Intro</span>
            <ArrowRight className="w-3.5 h-3.5 group-hover:translate-x-1 transition-transform" />
          </button>
        </div>

        {/* Center Animated Logo & Branding */}
        <div className="flex flex-col items-center justify-center text-center space-y-6 max-w-md z-10 my-auto">
          {/* Logo Mark with Pulse Ring */}
          <div className="relative flex items-center justify-center">
            <motion.div
              animate={{ scale: [1, 1.15, 1], rotate: [0, 180, 360] }}
              transition={{ duration: 8, repeat: Infinity, ease: 'linear' }}
              className="absolute w-36 h-36 rounded-full bg-gradient-to-r from-brand-500 via-purple-500 to-indigo-500 opacity-30 blur-xl"
            />

            <motion.div
              initial={{ scale: 0.7, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              transition={{ duration: 0.6, ease: 'easeOut' }}
              className="relative w-28 h-28 rounded-3xl bg-gradient-to-tr from-brand-600 via-indigo-600 to-purple-600 p-0.5 shadow-2xl shadow-brand-500/30 flex items-center justify-center border border-white/20"
            >
              <div className="w-full h-full rounded-[22px] bg-slate-950/80 backdrop-blur-xl flex items-center justify-center">
                <GraduationCap className="w-14 h-14 text-white drop-shadow-md" />
              </div>
            </motion.div>
          </div>

          {/* Title & Subtitle */}
          <motion.div
            initial={{ y: 15, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            transition={{ delay: 0.2, duration: 0.5 }}
            className="space-y-2"
          >
            <h1 className="text-3xl sm:text-4xl font-extrabold tracking-tight text-white drop-shadow-md">
              EduPilot <span className="text-transparent bg-clip-text bg-gradient-to-r from-brand-400 via-purple-300 to-indigo-300">AI</span>
            </h1>
            <p className="text-xs sm:text-sm text-slate-400 max-w-xs mx-auto leading-relaxed">
              Your Intelligent Multi-Agent Copilot for Global Education & Campus Navigation
            </p>
          </motion.div>

          {/* Status Step Card */}
          <motion.div
            key={stepIndex}
            initial={{ opacity: 0, y: 5 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -5 }}
            className="px-4 py-2.5 rounded-2xl bg-white/5 border border-white/10 backdrop-blur-md flex items-center gap-2.5 text-xs text-slate-200 shadow-lg"
          >
            <CurrentIcon className="w-4 h-4 text-brand-400 animate-bounce" />
            <span className="font-medium">{LOADING_STEPS[stepIndex].text}</span>
          </motion.div>
        </div>

        {/* Bottom Progress Bar */}
        <div className="w-full max-w-md space-y-2 z-10">
          <div className="flex items-center justify-between text-xs font-semibold text-slate-400 px-1">
            <span className="flex items-center gap-1 text-[11px]">
              <span className="w-2 h-2 rounded-full bg-brand-400 animate-ping" /> Loading Workspace
            </span>
            <span className="text-brand-400 font-mono font-bold text-xs">{Math.min(100, Math.round(progress))}%</span>
          </div>

          <div className="w-full h-2.5 bg-slate-900 rounded-full overflow-hidden border border-white/10 p-0.5 shadow-inner">
            <motion.div
              className="h-full bg-gradient-to-r from-brand-500 via-purple-500 to-indigo-500 rounded-full shadow-sm shadow-brand-500/50"
              style={{ width: `${progress}%` }}
              transition={{ ease: 'linear' }}
            />
          </div>

          <div className="flex items-center justify-between text-[10px] text-slate-500 pt-1">
            <span>Demo data - verify fees on official university pages</span>
            <span>202 Countries</span>
            <span>LangGraph 0.2 Engine</span>
          </div>
        </div>
      </motion.div>
    </AnimatePresence>
  )
}
