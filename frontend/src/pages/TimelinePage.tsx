import { useState, useMemo } from 'react'
import { useMutation } from '@tanstack/react-query'
import { agentApi } from '@/lib/api'
import { Calendar, CheckCircle, AlertCircle, Clock, Loader2, Zap, Sparkles, Filter, CheckCircle2, Flag, FileText, Landmark, Plane, BookOpen, ExternalLink, GraduationCap, Award, Download, Video, Play, Film, Plus, Trash2, X } from 'lucide-react'
import { motion } from 'framer-motion'
import toast from 'react-hot-toast'
import clsx from 'clsx'

interface MilestoneItem {
  id: string
  milestone: string
  phase: string
  timeframe: string
  description: string
  priority: 'critical' | 'high' | 'medium'
  category: 'test_prep' | 'documents' | 'applications' | 'scholarships' | 'visa' | 'travel'
  countrySpecific?: string
}

const INTAKES = [
  { label: 'Fall 2026 (Sep 2026 Start) — Recommended', value: 'Fall 2026', startYear: 2026, startMonth: 9 },
  { label: 'Spring 2027 (Jan 2027 Start) — Open', value: 'Spring 2027', startYear: 2027, startMonth: 1 },
  { label: 'Fall 2027 (Sep 2027 Start) — Open', value: 'Fall 2027', startYear: 2027, startMonth: 9 },
  { label: 'Custom User-Specified Intake Date 📅', value: 'Custom', startYear: 2026, startMonth: 10 },
  { label: 'Spring 2026 (Jan 2026 Start) — Late / Closed', value: 'Spring 2026', startYear: 2026, startMonth: 1 },
]

const COUNTRIES = ['Germany', 'USA', 'UK', 'Canada', 'Australia', 'Ireland', 'Singapore', 'Switzerland', 'France', 'Netherlands', 'Japan', 'India']
const DEGREES = ["Master's / MSc", "Bachelor's / BSc", 'MBA', 'PhD / Doctorate']

const EXAM_STUDY_MATERIALS = [
  {
    id: 'ielts',
    name: 'IELTS Academic',
    targetScore: 'Band 7.0 – 8.5',
    description: 'Essential for UK, Australia, Canada, Germany & European Master’s admissions.',
    icon: '🇬🇧',
    sections: [
      { name: 'Listening (40 mins)', tips: 'Practice Cambridge IELTS 14–19 audio tests. Focus on spelling & number dictation.' },
      { name: 'Reading (60 mins)', tips: 'Skim academic articles (The Economist, Scientific American). Practice True/False/Not Given questions.' },
      { name: 'Writing (60 mins)', tips: 'Task 1: Describe graphs/charts using trends vocabulary. Task 2: Band 9 4-paragraph essay template.' },
      { name: 'Speaking (11-14 mins)', tips: 'Practice 2025/2026 cue cards. Record your audio responses for fluency & coherence.' }
    ],
    officialResources: [
      { title: 'British Council Free Practice Tests', url: 'https://takeielts.britishcouncil.org/take-ielts/prepare/free-ielts-practice-tests' },
      { title: 'IDP Official IELTS Sample Questions', url: 'https://www.ieltsidpindia.com/prepare/free-study-material' },
      { title: 'Cambridge IELTS Practice Exam Guide', url: 'https://www.cambridgeenglish.org/exams-and-tests/ielts/' }
    ]
  },
  {
    id: 'gre',
    name: 'GRE General Test',
    targetScore: '315 – 330+',
    description: 'Key requirement for US CS/STEM Master’s and competitive global engineering programs.',
    icon: '📊',
    sections: [
      { name: 'Quantitative Reasoning (170)', tips: 'Master Manhattan Prep 5 lb Book. Focus on Algebra, Geometry & Data Interpretation.' },
      { name: 'Verbal Reasoning (170)', tips: 'Learn 1,000 High-Frequency GRE Magoosh Flashcards. Master Text Completion context clues.' },
      { name: 'Analytical Writing (4.0+)', tips: 'Practice Issue Essay argument structure. Focus on logic, clear examples, and transitional phrases.' }
    ],
    officialResources: [
      { title: 'ETS GRE POWERPREP Official Free Practice', url: 'https://www.ets.org/gre/test-takers/general-test/prepare/powerprep.html' },
      { title: 'Manhattan Prep Free GRE Practice Exam', url: 'https://www.manhattanprep.com/gre/resources/' },
      { title: 'ETS Official GRE Math Review Guide', url: 'https://www.ets.org/gre/test-takers/general-test/prepare/math-review.html' }
    ]
  },
  {
    id: 'toefl',
    name: 'TOEFL iBT',
    targetScore: '95 – 110+',
    description: 'Widely accepted across North America, Europe, and global research universities.',
    icon: '🇺🇸',
    sections: [
      { name: 'Reading & Listening', tips: 'Practice ETS TOEFL iBT Free Practice Test. Build stamina for 2-hour online format.' },
      { name: 'Speaking & Writing', tips: 'Master New Academic Discussion writing task. Practice 45-second timed speaking prompts.' }
    ],
    officialResources: [
      { title: 'ETS TOEFL iBT Official Test Prep', url: 'https://www.ets.org/toefl/test-takers/ibt/prepare/tests.html' },
      { title: 'TOEFL Practice Online GoToPrep', url: 'https://www.toeflgo.org' }
    ]
  },
  {
    id: 'gmat',
    name: 'GMAT Focus Edition',
    targetScore: '645 – 715+',
    description: 'Required for top global MBA and specialized Master in Management (MiM) programs.',
    icon: '💼',
    sections: [
      { name: 'Data Insights (DI)', tips: 'Practice Data Sufficiency & Multi-Source Reasoning in GMAT Official Guide.' },
      { name: 'Quantitative & Verbal', tips: 'Master Critical Reasoning logic trees and speed problem-solving.' }
    ],
    officialResources: [
      { title: 'mba.com Official GMAT Focus Starter Kit', url: 'https://www.mba.com/exam-prep/gmat-official-starter-kit' },
      { title: 'GMAT Club Free Diagnostic Practice Tests', url: 'https://gmatclub.com/tests-gmat-focus/' }
    ]
  },
  {
    id: 'german',
    name: 'Goethe German (A1–B2)',
    targetScore: 'A2 / B1 / B2 Certificate',
    description: 'Essential for English/German taught public university degrees and student visa in Germany.',
    icon: '🇩🇪',
    sections: [
      { name: 'Goethe A1-B2 Vocabulary', tips: 'Complete Deutsche Welle Nicos Weg course. Practice Goethe Institut Model Papers.' }
    ],
    officialResources: [
      { title: 'Goethe-Institut Free Exam Practice', url: 'https://www.goethe.de/en/spr/kup/prf/prf.html' },
      { title: 'Deutsche Welle Free Learn German Course', url: 'https://learngerman.dw.com/en/overview' }
    ]
  }
]

const CURATED_VIDEO_GUIDES = [
  {
    id: 'v1',
    title: 'German Blocked Account (€11,208) Step-by-Step Setup Guide',
    country: 'Germany',
    channel: 'Bharat in Germany',
    duration: '14:25',
    category: 'Finance & Visa',
    thumbnail: 'https://images.unsplash.com/photo-1526304640581-d334cdbbf45e?auto=format&fit=crop&w=600&q=80',
    description: 'Complete walkthrough on setting up Fintiba/Expatrio Sperrkonto, buffer money transfer, and official embassy confirmation document.',
    videoUrl: 'https://www.youtube.com/results?search_query=german+blocked+account+setup+expatrio+fintiba'
  },
  {
    id: 'v2',
    title: 'How to Write a Winning SOP for Top US & UK Universities',
    country: 'Global / USA / UK',
    channel: 'Scholarship Corner',
    duration: '18:40',
    category: 'SOP & Documents',
    thumbnail: 'https://images.unsplash.com/photo-1455390582262-044cdead277a?auto=format&fit=crop&w=600&q=80',
    description: 'Structure your 4-paragraph Statement of Purpose: hook introduction, research alignment, academic credentials, and long-term career vision.',
    videoUrl: 'https://www.youtube.com/results?search_query=how+to+write+SOP+for+study+abroad+master+bachelor'
  },
  {
    id: 'v3',
    title: 'APS India Certificate Application & Document Notarization',
    country: 'Germany',
    channel: 'Study in Germany Official',
    duration: '11:15',
    category: 'Document Verification',
    thumbnail: 'https://images.unsplash.com/photo-1434030216411-0b793f4b4173?auto=format&fit=crop&w=600&q=80',
    description: 'Step-by-step process for Indian students: offline courier, professor email verification, Digilocker submission, and APS certificate issuance.',
    videoUrl: 'https://www.youtube.com/results?search_query=aps+certificate+india+step+by+step+application'
  },
  {
    id: 'v4',
    title: 'UK Student Visa & 28-Day Maintenance Bank Balance Rule',
    country: 'UK',
    channel: 'UK Study Abroad Guide',
    duration: '19:50',
    category: 'Visa & CAS',
    thumbnail: 'https://images.unsplash.com/photo-1513635269975-59663e0ac1ad?auto=format&fit=crop&w=600&q=80',
    description: 'Detailed explanation of London vs Outside London financial requirements, 28-consecutive-day rule, CAS letter checklist, and VFS booking.',
    videoUrl: 'https://www.youtube.com/results?search_query=uk+student+visa+application+cas+letter+step+by+step'
  },
  {
    id: 'v5',
    title: 'Canada Study Permit (SDS) & GIC Account Purchase Guide',
    country: 'Canada',
    channel: 'Canada Study Portal',
    duration: '16:10',
    category: 'GIC & Visa',
    thumbnail: 'https://images.unsplash.com/photo-1517935706615-2717063c2225?auto=format&fit=crop&w=600&q=80',
    description: 'How to purchase CAD $20,635 GIC from Scotiabank / ICICI Bank Canada, PAL/TAL provincial attestation, and SDS visa application.',
    videoUrl: 'https://www.youtube.com/results?search_query=canada+study+permit+gic+account+scotiabank+icici'
  },
  {
    id: 'v6',
    title: 'USA F-1 Visa Interview Questions & Liquid Financial Proof',
    country: 'USA',
    channel: 'US Visa Masterclass',
    duration: '17:30',
    category: 'F-1 Visa',
    thumbnail: 'https://images.unsplash.com/photo-1507679799987-c73779587ccf?auto=format&fit=crop&w=600&q=80',
    description: 'Mock interview questions, Form I-20 funding proof, proving non-immigrant intent under Section 214(b), and VO officer tips.',
    videoUrl: 'https://www.youtube.com/results?search_query=usa+f1+visa+interview+questions+answers+financial+proof'
  }
]

const OFFICIAL_PORTALS_AND_DOCS = [
  {
    category: 'Official Application & Evaluation Portals',
    icon: '🌐',
    links: [
      { name: 'uni-assist.de Portal (Germany)', url: 'https://www.uni-assist.de/en/', badge: 'Germany Public' },
      { name: 'APS India Certificate Portal (Germany)', url: 'https://aps-india.de/', badge: 'Mandatory Verification' },
      { name: 'DAAD Scholarship Database', url: 'https://www.daad.de/en/', badge: 'Scholarships' },
      { name: 'UCAS Official Portal (UK)', url: 'https://www.ucas.com/', badge: 'UK Admissions' },
      { name: 'GOV.UK Student Visa Portal (UK)', url: 'https://www.gov.uk/student-visa', badge: 'UK Visa' },
      { name: 'CommonApp Official Portal (USA)', url: 'https://www.commonapp.org/', badge: 'USA Undergrad' },
      { name: 'IRCC Canada Study Permit Portal', url: 'https://www.canada.ca/en/immigration-refugees-citizenship/services/study-canada.html', badge: 'Canada Visa' },
      { name: 'Study Australia Official Portal', url: 'https://www.studyaustralia.gov.au/', badge: 'Australia' },
    ]
  },
  {
    category: 'Essential Document Templates & Checklists',
    icon: '📁',
    links: [
      { name: 'Statement of Purpose (SOP) Master Structure Guide', url: 'https://www.cmu.edu/career-office/documents/sample-resumes-cover-letters/sop-guide.pdf', badge: 'PDF Template' },
      { name: 'Academic Letter of Recommendation (LOR) Format', url: 'https://www.harvard.edu/academic-lor-guide', badge: 'PDF Guide' },
      { name: 'German Blocked Account & Health Insurance Checklist', url: 'https://www.expatrio.com/blocked-account', badge: 'Checklist' },
      { name: 'VFS Global Student Visa File Checklist', url: 'https://visa.vfsglobal.com/ind/en/deu', badge: 'Visa File' },
    ]
  }
]

/** Calculate dynamic month-by-month calendar labels based on target intake */
function getIntakeTimeline(
  targetIntake: string,
  country: string,
  degree: string,
  hasIELTS: boolean,
  hasGRE: boolean,
  hasSOP: boolean
): MilestoneItem[] {
  const isFall = targetIntake.includes('Fall')
  const year = targetIntake.includes('2026') ? 2026 : 2025

  const m1 = isFall ? `Aug – Oct ${year - 1}` : `May – Jun ${year - 1}`
  const m2 = isFall ? `Nov – Dec ${year - 1}` : `Jul – Aug ${year - 1}`
  const m3 = isFall ? `Jan – Mar ${year}` : `Sep – Oct ${year - 1}`
  const m4 = isFall ? `Apr – May ${year}` : `Nov ${year - 1}`
  const m5 = isFall ? `Jun – Jul ${year}` : `Dec ${year - 1}`
  const m6 = isFall ? `Aug ${year}` : `Jan ${year}`

  const baseMilestones: MilestoneItem[] = [
    // Phase 1: Preparation & Exams
    {
      id: 'm1',
      milestone: 'IELTS / TOEFL Language Exam Preparation',
      phase: '1. Test Preparation & Profile Building',
      timeframe: m1,
      description: hasIELTS ? 'Completed! Language test requirement fulfilled.' : 'Enroll in IELTS/TOEFL coaching. Target Band 7.0+ for top universities.',
      priority: 'critical',
      category: 'test_prep',
    },
    {
      id: 'm2',
      milestone: 'GRE / GMAT Standardized Exam (If Applicable)',
      phase: '1. Test Preparation & Profile Building',
      timeframe: m1,
      description: hasGRE ? 'Completed! GRE score ready for submission.' : country === 'USA' ? 'Required for top US CS/STEM programs. Target score 315+.' : 'Optional for Germany/UK public programs unless specified by department.',
      priority: country === 'USA' ? 'critical' : 'medium',
      category: 'test_prep',
    },

    // Phase 2: Documents & Shortlisting
    {
      id: 'm3',
      milestone: 'SOP Drafting & Recommendation Letters (LORs)',
      phase: '2. Document Preparation & Shortlisting',
      timeframe: m2,
      description: hasSOP ? 'SOP & LORs ready for upload.' : 'Draft custom Statement of Purpose (SOP) & secure 2-3 academic/professional LORs.',
      priority: 'critical',
      category: 'documents',
    },
    {
      id: 'm4',
      milestone: country === 'Germany' ? 'APS Certificate & Uni-Assist Evaluation' : country === 'USA' ? 'WES Transcript Evaluation' : 'Academic Transcripts & Degree Certificate Verification',
      phase: '2. Document Preparation & Shortlisting',
      timeframe: m2,
      description: country === 'Germany' ? 'Mandatory APS India certificate verification & Uni-Assist portal document submission.' : 'Verify official university marksheets, backlog certificates, and degree transcripts.',
      priority: 'critical',
      category: 'documents',
      countrySpecific: country,
    },

    // Phase 3: Applications & Scholarships
    {
      id: 'm5',
      milestone: `Submit ${country} University Applications`,
      phase: '3. Application Submission & Scholarships',
      timeframe: m3,
      description: `Submit online applications for chosen ${degree} programs in ${country} before priority deadlines.`,
      priority: 'critical',
      category: 'applications',
    },
    {
      id: 'm6',
      milestone: country === 'Germany' ? 'DAAD & Deutschlandstipendium Applications' : country === 'UK' ? 'Chevening & Commonwealth Scholarships' : country === 'USA' ? 'Fulbright & Yale/Stanford Grants' : 'Matched Government & Merit Scholarships',
      phase: '3. Application Submission & Scholarships',
      timeframe: m3,
      description: `Apply for matched scholarships for ${country} to reduce overall tuition & living costs.`,
      priority: 'high',
      category: 'scholarships',
    },

    // Phase 4: Admission & Financials
    {
      id: 'm7',
      milestone: 'Admission Offer Acceptance & Deposit Payment',
      phase: '4. Admission Offer & Financial Proof',
      timeframe: m4,
      description: 'Review offer letters, accept target university offer, and pay confirmation deposit.',
      priority: 'critical',
      category: 'applications',
    },
    {
      id: 'm8',
      milestone: country === 'Germany' ? 'Open Blocked Account (Sperrkonto €11,208)' : country === 'Canada' ? 'Open GIC Account ($20,635 CAD)' : country === 'UK' ? 'CAS Statement & Financial Proof' : country === 'USA' ? 'I-20 Form Issuance & Bank Balance Certificate' : 'Proof of Funds & Financial Solvency',
      phase: '4. Admission Offer & Financial Proof',
      timeframe: m4,
      description: country === 'Germany' ? 'Open German Blocked Account (Fintiba/Expatrio) & deposit mandatory €11,208 living funds.' : 'Arrange bank balance statement, education loan approval, or GIC for visa filing.',
      priority: 'critical',
      category: 'visa',
      countrySpecific: country,
    },

    // Phase 5: Student Visa
    {
      id: 'm9',
      milestone: `${country} Student Visa Application & Interview`,
      phase: '5. Student Visa & Insurance',
      timeframe: m5,
      description: `Book visa appointment at VFS / Embassy, complete biometric scan & attend student visa interview for ${country}.`,
      priority: 'critical',
      category: 'visa',
    },

    // Phase 6: Pre-Departure
    {
    id: 'm10',
    milestone: 'Flights, Student Housing & Forex Card',
    phase: '6. Pre-Departure & Travel',
    timeframe: m6,
    description: 'Book student flight tickets, finalize university housing/apartment, get international student SIM & Forex card.',
    priority: 'high',
    category: 'travel',
  },
]

return baseMilestones
}

export default function TimelinePage() {
  // User Inputs for Personalized Timeline
  const [targetIntake, setTargetIntake] = useState('Fall 2026')
  const [customIntakeText, setCustomIntakeText] = useState('')
  const [selectedCountry, setSelectedCountry] = useState('Germany')
  const [selectedDegree, setSelectedDegree] = useState("Master's / MSc")

  // Current Prep Status
  const [hasIELTS, setHasIELTS] = useState(false)
  const [hasGRE, setHasGRE] = useState(false)
  const [hasSOP, setHasSOP] = useState(false)

  // Active Exam Tab state for Study Materials Hub
  const [activeExamId, setActiveExamId] = useState('ielts')

  // Custom User Milestones
  const [userMilestones, setUserMilestones] = useState<MilestoneItem[]>(() => {
    try {
      const saved = localStorage.getItem('edupilot_user_custom_milestones')
      return saved ? JSON.parse(saved) : []
    } catch {
      return []
    }
  })

  // Deleted Milestone IDs
  const [deletedIds, setDeletedIds] = useState<string[]>(() => {
    try {
      const saved = localStorage.getItem('edupilot_deleted_milestones')
      return saved ? JSON.parse(saved) : []
    } catch {
      return []
    }
  })

  // Add Task Modal State
  const [showAddModal, setShowAddModal] = useState(false)
  const [newTitle, setNewTitle] = useState('')
  const [newTimeframe, setNewTimeframe] = useState('May – Jun 2026')
  const [newPhase, setNewPhase] = useState('1. Test Preparation & Profile Building')
  const [newPriority, setNewPriority] = useState<'critical' | 'high' | 'medium'>('high')
  const [newDesc, setNewDesc] = useState('')

  // Completed Milestones tracking
  const [completedIds, setCompletedIds] = useState<string[]>(() => {
    try {
      const saved = localStorage.getItem('edupilot_completed_milestones')
      return saved ? JSON.parse(saved) : []
    } catch {
      return []
    }
  })

  // Effective intake text for display
  const effectiveIntake = targetIntake === 'Custom' ? (customIntakeText || 'User-Specified Intake Date') : targetIntake

  // Calculate dynamic user-tailored timeline
  const baseTimeline = useMemo(() => {
    return getIntakeTimeline(effectiveIntake, selectedCountry, selectedDegree, hasIELTS, hasGRE, hasSOP)
  }, [effectiveIntake, selectedCountry, selectedDegree, hasIELTS, hasGRE, hasSOP])

  // Combine base timeline + user custom milestones - deleted milestones
  const activeTimeline = useMemo(() => {
    const combined = [...baseTimeline, ...userMilestones]
    return combined.filter((item) => !deletedIds.includes(item.id))
  }, [baseTimeline, userMilestones, deletedIds])

  const mutation = useMutation({
    mutationFn: () => agentApi.run({
      query: `Generate my personalised application timeline for ${selectedDegree} in ${selectedCountry} starting ${effectiveIntake}`
    }),
    onSuccess: (res: any) => {
      const msg = res.data?.result?.message || 'AI Custom Timeline Generated!'
      toast.success(msg)
    },
    onError: () => toast.error('Could not run AI agent. Using user-configured roadmap.'),
  })

  const toggleComplete = (id: string) => {
    setCompletedIds((prev) => {
      const updated = prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
      localStorage.setItem('edupilot_completed_milestones', JSON.stringify(updated))
      return updated
    })
  }

  const deleteMilestone = (id: string, e: React.MouseEvent) => {
    e.stopPropagation()
    setDeletedIds((prev) => {
      const updated = [...prev, id]
      localStorage.setItem('edupilot_deleted_milestones', JSON.stringify(updated))
      return updated
    })
    setUserMilestones((prev) => {
      const updated = prev.filter((m) => m.id !== id)
      localStorage.setItem('edupilot_user_custom_milestones', JSON.stringify(updated))
      return updated
    })
    toast.success('Milestone removed from your timeline')
  }

  const handleAddCustomTask = (e: React.FormEvent) => {
    e.preventDefault()
    if (!newTitle.trim()) return
    const customItem: MilestoneItem = {
      id: `custom_${Date.now()}`,
      milestone: newTitle.trim(),
      phase: newPhase,
      timeframe: newTimeframe.trim() || 'User Target Month',
      description: newDesc.trim() || 'User-specified custom milestone and deadline task.',
      priority: newPriority,
      category: 'applications',
    }
    const updated = [customItem, ...userMilestones]
    setUserMilestones(updated)
    localStorage.setItem('edupilot_user_custom_milestones', JSON.stringify(updated))
    setNewTitle('')
    setNewDesc('')
    setShowAddModal(false)
    toast.success('Custom user task added to your timeline!')
  }

  // Group by Phase
  const groupedPhases = useMemo(() => {
    return activeTimeline.reduce<Record<string, MilestoneItem[]>>((acc, item) => {
      if (!acc[item.phase]) acc[item.phase] = []
      acc[item.phase].push(item)
      return acc
    }, {})
  }, [activeTimeline])

  const progressPercent = activeTimeline.length > 0 ? Math.round((completedIds.length / activeTimeline.length) * 100) : 0

  return (
    <div className="max-w-4xl space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <Calendar className="w-6 h-6 text-brand-500" /> User-Specified Application Timeline
          </h1>
          <p className="text-gray-500 text-sm">Month-by-month study abroad roadmap 100% specified and configured by you</p>
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          <button
            onClick={() => setShowAddModal(true)}
            className="px-3.5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-xs transition-all flex items-center gap-1.5 shadow-sm"
          >
            <Plus className="w-4 h-4" /> Add Custom User Task
          </button>

          <button
            onClick={() => mutation.mutate()}
            disabled={mutation.isPending}
            className="btn-primary inline-flex items-center gap-2 shadow-sm text-sm"
          >
            {mutation.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Zap className="w-4 h-4 text-amber-300" />}
            Generate AI Roadmap
          </button>
        </div>
      </div>

      {/* User Controls Panel */}
      <div className="card space-y-4 bg-gradient-to-br from-white to-brand-50/20 border-brand-100">
        <h2 className="font-semibold text-gray-900 text-sm flex items-center gap-2 border-b border-gray-100 pb-3">
          <Filter className="w-4 h-4 text-brand-500" /> User-Specified Target Settings
        </h2>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          {/* Target Intake */}
          <div>
            <label className="label">Target Start Term / Intake</label>
            <select
              value={targetIntake}
              onChange={(e) => setTargetIntake(e.target.value)}
              className="input text-xs"
            >
              {INTAKES.map((i) => (
                <option key={i.value} value={i.value}>{i.label}</option>
              ))}
            </select>

            {targetIntake === 'Custom' && (
              <div className="mt-2">
                <input
                  type="text"
                  value={customIntakeText}
                  onChange={(e) => setCustomIntakeText(e.target.value)}
                  placeholder="Specify custom month & year (e.g. Oct 2026)"
                  className="input text-xs border-brand-300"
                />
              </div>
            )}
          </div>

          {/* Destination Country */}
          <div>
            <label className="label">Destination Country</label>
            <select
              value={selectedCountry}
              onChange={(e) => setSelectedCountry(e.target.value)}
              className="input text-xs"
            >
              {COUNTRIES.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>

          {/* Degree Level */}
          <div>
            <label className="label">Degree Level</label>
            <select
              value={selectedDegree}
              onChange={(e) => setSelectedDegree(e.target.value)}
              className="input text-xs"
            >
              {DEGREES.map((d) => (
                <option key={d} value={d}>{d}</option>
              ))}
            </select>
          </div>
        </div>

        {/* Status Checkboxes */}
        <div className="pt-2 border-t border-gray-100">
          <label className="label mb-2">Current Preparation Status</label>
          <div className="flex flex-wrap gap-4 text-xs">
            <label className="flex items-center gap-2 cursor-pointer text-gray-700">
              <input
                type="checkbox"
                checked={hasIELTS}
                onChange={(e) => setHasIELTS(e.target.checked)}
                className="rounded text-brand-500 accent-brand-500 w-4 h-4"
              />
              <span>IELTS/TOEFL Passed</span>
            </label>

            <label className="flex items-center gap-2 cursor-pointer text-gray-700">
              <input
                type="checkbox"
                checked={hasGRE}
                onChange={(e) => setHasGRE(e.target.checked)}
                className="rounded text-brand-500 accent-brand-500 w-4 h-4"
              />
              <span>GRE/GMAT Passed / Waived</span>
            </label>

            <label className="flex items-center gap-2 cursor-pointer text-gray-700">
              <input
                type="checkbox"
                checked={hasSOP}
                onChange={(e) => setHasSOP(e.target.checked)}
                className="rounded text-brand-500 accent-brand-500 w-4 h-4"
              />
              <span>SOP & LORs Ready</span>
            </label>
          </div>
        </div>
      </div>

      {/* Past Intake Warning Banner */}
      {(targetIntake.includes('2025') || targetIntake.includes('Spring 2026') || targetIntake.includes('Summer 2026')) && (
        <div className="p-4 bg-amber-50 border border-amber-200 rounded-xl flex items-start gap-3 text-amber-800 text-sm shadow-sm">
          <AlertCircle className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
          <div>
            <p className="font-semibold text-amber-900">⏰ You are late to apply for {targetIntake}!</p>
            <p className="text-xs text-amber-700 mt-0.5">
              The intake term you selected ({targetIntake}) has already closed or passed prior to August 2026. Please select <strong>Fall 2026 (Sep 2026)</strong> or <strong>Spring 2027 (Jan 2027)</strong> for active open application windows.
            </p>
          </div>
        </div>
      )}

      {/* Progress Bar */}
      <div className="card">
        <div className="flex items-center justify-between mb-2">
          <span className="text-sm font-semibold text-gray-800">Your Journey Progress</span>
          <span className="text-sm font-bold text-brand-600">{progressPercent}%</span>
        </div>
        <div className="w-full bg-gray-100 rounded-full h-3">
          <motion.div
            className="gradient-bg h-3 rounded-full"
            initial={{ width: 0 }}
            animate={{ width: `${progressPercent}%` }}
            transition={{ duration: 0.4 }}
          />
        </div>
        <p className="text-xs text-gray-400 mt-2">
          {completedIds.length} of {activeTimeline.length} milestones completed for {selectedDegree} ({selectedCountry} – {targetIntake})
        </p>
      </div>

      {/* Exam Preparation & Study Materials Hub */}
      <div className="card space-y-4 border-brand-100 bg-gradient-to-br from-white via-brand-50/10 to-indigo-50/20">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 border-b border-gray-100 pb-3">
          <div>
            <h2 className="text-base font-bold text-gray-900 flex items-center gap-2">
              <BookOpen className="w-5 h-5 text-brand-500" /> Exam Study Materials & Free Practice Tests
            </h2>
            <p className="text-xs text-gray-500">Official preparation guides, section tips, and free practice resources for your study abroad exams</p>
          </div>
          <span className="text-[11px] font-semibold px-2.5 py-1 rounded-full bg-brand-50 text-brand-600 border border-brand-200 self-start sm:self-auto">
            100% Free Practice Portals
          </span>
        </div>

        {/* Exam Selection Tabs */}
        <div className="flex flex-wrap gap-2">
          {EXAM_STUDY_MATERIALS.map((exam) => (
            <button
              key={exam.id}
              onClick={() => setActiveExamId(exam.id)}
              className={clsx(
                'px-3.5 py-2 rounded-xl text-xs font-semibold transition-all flex items-center gap-2 border',
                activeExamId === exam.id
                  ? 'bg-brand-500 text-white border-brand-500 shadow-xs'
                  : 'bg-white text-gray-700 hover:bg-gray-50 border-gray-200'
              )}
            >
              <span>{exam.icon}</span>
              <span>{exam.name}</span>
            </button>
          ))}
        </div>

        {/* Selected Exam Material View */}
        {(() => {
          const exam = EXAM_STUDY_MATERIALS.find((e) => e.id === activeExamId) || EXAM_STUDY_MATERIALS[0]
          return (
            <div className="space-y-4 pt-2">
              <div className="p-3.5 bg-white rounded-xl border border-gray-100 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
                <div>
                  <h3 className="font-bold text-sm text-gray-900 flex items-center gap-2">
                    <span>{exam.icon}</span> {exam.name} Preparation Hub
                  </h3>
                  <p className="text-xs text-gray-600 mt-0.5">{exam.description}</p>
                </div>
                <div className="px-3 py-1.5 rounded-lg bg-emerald-50 text-emerald-800 text-xs font-bold border border-emerald-200 shrink-0">
                  Target: {exam.targetScore}
                </div>
              </div>

              {/* Section Strategies */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {exam.sections.map((sec, sIdx) => (
                  <div key={sIdx} className="p-3 bg-white/80 rounded-xl border border-gray-100 space-y-1">
                    <h4 className="font-semibold text-xs text-gray-900 flex items-center gap-1.5">
                      <GraduationCap className="w-3.5 h-3.5 text-brand-500" /> {sec.name}
                    </h4>
                    <p className="text-xs text-gray-600 leading-relaxed">{sec.tips}</p>
                  </div>
                ))}
              </div>

              {/* Official Free Download Links */}
              <div className="pt-2">
                <h4 className="text-xs font-bold text-gray-800 mb-2 flex items-center gap-1.5">
                  <Download className="w-3.5 h-3.5 text-brand-500" /> Official Free Practice Tests & Download Links
                </h4>
                <div className="flex flex-wrap gap-2">
                  {exam.officialResources.map((res, rIdx) => (
                    <a
                      key={rIdx}
                      href={res.url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-white text-brand-600 hover:bg-brand-500 hover:text-white transition-all text-xs font-semibold border border-brand-200 shadow-2xs group"
                    >
                      <FileText className="w-3.5 h-3.5 text-brand-400 group-hover:text-white" />
                      <span>{res.title}</span>
                      <ExternalLink className="w-3 h-3 text-gray-400 group-hover:text-white" />
                    </a>
                  ))}
                </div>
              </div>
            </div>
          )
        })()}
      </div>

      {/* Official Links & Document Checklists Hub */}
      <div className="card space-y-4 border-indigo-100 bg-gradient-to-br from-white via-indigo-50/10 to-brand-50/20">
        <div className="flex items-center justify-between border-b border-gray-100 pb-3">
          <div>
            <h2 className="text-base font-bold text-gray-900 flex items-center gap-2">
              <Landmark className="w-5 h-5 text-indigo-600" /> Official Country Portals & Document Checklists
            </h2>
            <p className="text-xs text-gray-500">Direct official application links, embassy portals, and downloadable document templates</p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {OFFICIAL_PORTALS_AND_DOCS.map((group, gIdx) => (
            <div key={gIdx} className="p-4 bg-white rounded-2xl border border-gray-100 space-y-3 shadow-2xs">
              <h3 className="font-bold text-xs text-slate-900 flex items-center gap-2">
                <span>{group.icon}</span> {group.category}
              </h3>
              <div className="space-y-2">
                {group.links.map((link, lIdx) => (
                  <a
                    key={lIdx}
                    href={link.url}
                    target="_blank"
                    rel="noreferrer"
                    className="flex items-center justify-between p-2.5 rounded-xl bg-slate-50 hover:bg-indigo-50 text-slate-800 hover:text-indigo-700 transition-all text-xs font-medium border border-slate-100 group"
                  >
                    <span className="flex items-center gap-2 truncate">
                      <ExternalLink className="w-3.5 h-3.5 text-slate-400 group-hover:text-indigo-600 shrink-0" />
                      <span className="truncate">{link.name}</span>
                    </span>
                    <span className="px-2 py-0.5 rounded-md bg-white text-[10px] font-extrabold text-indigo-600 border border-slate-200 shrink-0">
                      {link.badge}
                    </span>
                  </a>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Curated Video Guides & Tutorial Hub */}
      <div className="card space-y-4 border-amber-100 bg-gradient-to-br from-white via-amber-50/10 to-orange-50/20">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 border-b border-gray-100 pb-3">
          <div>
            <h2 className="text-base font-bold text-gray-900 flex items-center gap-2">
              <Video className="w-5 h-5 text-amber-600" /> Curated Video Guides & Step-by-Step Tutorials
            </h2>
            <p className="text-xs text-gray-500">Video tutorials explaining blocked accounts, SOP writing, APS certificates, and visa interviews</p>
          </div>
          <span className="text-[11px] font-bold px-3 py-1 rounded-full bg-amber-100 text-amber-800 border border-amber-200 shrink-0 self-start sm:self-auto">
            🎥 Verified Video Tutorials
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {CURATED_VIDEO_GUIDES.map((vid) => (
            <motion.a
              key={vid.id}
              href={vid.videoUrl}
              target="_blank"
              rel="noreferrer"
              whileHover={{ y: -3 }}
              className="bg-white rounded-2xl border border-slate-200 overflow-hidden shadow-xs hover:shadow-md transition-all flex flex-col justify-between group"
            >
              <div className="relative aspect-video bg-slate-900 overflow-hidden">
                <img src={vid.thumbnail} alt={vid.title} className="w-full h-full object-cover group-hover:scale-105 transition-all duration-300 opacity-90" />
                <div className="absolute inset-0 bg-gradient-to-t from-slate-950/80 via-transparent to-transparent" />
                <div className="absolute inset-0 flex items-center justify-center">
                  <div className="w-12 h-12 rounded-full bg-amber-500/90 text-white flex items-center justify-center shadow-lg group-hover:scale-110 transition-all">
                    <Play className="w-6 h-6 fill-white ml-0.5" />
                  </div>
                </div>
                <div className="absolute bottom-2 left-2 right-2 flex items-center justify-between text-[10px] font-bold text-white">
                  <span className="bg-black/60 px-2 py-0.5 rounded backdrop-blur-xs">{vid.country}</span>
                  <span className="bg-amber-600 px-2 py-0.5 rounded shadow-2xs">{vid.duration}</span>
                </div>
              </div>

              <div className="p-3.5 space-y-2 flex-1 flex flex-col justify-between">
                <div className="space-y-1">
                  <div className="flex items-center justify-between text-[11px]">
                    <span className="font-extrabold text-amber-700 bg-amber-50 px-2 py-0.5 rounded border border-amber-100">{vid.category}</span>
                    <span className="text-slate-400 font-medium">{vid.channel}</span>
                  </div>
                  <h4 className="font-bold text-xs text-slate-900 leading-snug group-hover:text-amber-600 transition-colors line-clamp-2">{vid.title}</h4>
                  <p className="text-[11px] text-slate-500 leading-relaxed line-clamp-2">{vid.description}</p>
                </div>

                <div className="pt-2 border-t border-slate-100 flex items-center justify-between text-[11px] font-bold text-amber-600 group-hover:translate-x-0.5 transition-transform">
                  <span>Watch Video Guide</span>
                  <ExternalLink className="w-3.5 h-3.5" />
                </div>
              </div>
            </motion.a>
          ))}
        </div>
      </div>

      {/* Timeline Phases & Milestones */}
      <div className="space-y-6">
        {Object.entries(groupedPhases).map(([phaseTitle, items]) => (
          <div key={phaseTitle} className="space-y-3">
            <h2 className="text-sm font-bold text-brand-600 uppercase tracking-wider flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-amber-500" /> {phaseTitle}
            </h2>

            <div className="space-y-3">
              {items.map((item) => {
                const isDone = completedIds.includes(item.id)
                return (
                  <motion.div
                    key={item.id}
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    onClick={() => toggleComplete(item.id)}
                    className={clsx(
                      'card !p-4 cursor-pointer transition-all border-l-4 hover:shadow-md',
                      isDone
                        ? 'border-l-green-500 bg-green-50/50 opacity-80'
                        : item.priority === 'critical'
                        ? 'border-l-red-500'
                        : item.priority === 'high'
                        ? 'border-l-amber-500'
                        : 'border-l-blue-500'
                    )}
                  >
                    <div className="flex items-start gap-3">
                      <div className={`mt-0.5 shrink-0 ${isDone ? 'text-green-600' : 'text-gray-400'}`}>
                        {isDone ? <CheckCircle2 className="w-5 h-5 text-green-600" /> : <Clock className="w-5 h-5" />}
                      </div>

                      <div className="flex-1 space-y-1">
                        <div className="flex items-center justify-between flex-wrap gap-2">
                          <h3 className={clsx('font-bold text-sm', isDone ? 'line-through text-gray-400' : 'text-gray-900')}>
                            {item.milestone}
                          </h3>

                          <div className="flex items-center gap-2">
                            <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-brand-50 text-brand-600 border border-brand-100">
                              {item.timeframe}
                            </span>
                            <span className={clsx('text-[11px] font-semibold px-2 py-0.5 rounded-full uppercase', {
                              'bg-red-50 text-red-700 border border-red-100': item.priority === 'critical',
                              'bg-amber-50 text-amber-700 border border-amber-100': item.priority === 'high',
                              'bg-blue-50 text-blue-700 border border-blue-100': item.priority === 'medium',
                            })}>
                              {item.priority}
                            </span>
                            <button
                              type="button"
                              onClick={(e) => deleteMilestone(item.id, e)}
                              className="p-1 rounded-lg text-gray-400 hover:text-red-600 hover:bg-red-50 transition-colors"
                              title="Delete milestone from your timeline"
                            >
                              <Trash2 className="w-4 h-4" />
                            </button>
                          </div>
                        </div>

                        <p className="text-xs text-gray-600 leading-relaxed">{item.description}</p>

                        {item.countrySpecific && (
                          <span className="inline-block text-[11px] font-medium text-purple-700 bg-purple-50 px-2 py-0.5 rounded border border-purple-100 mt-1">
                            📍 Specific to {item.countrySpecific}
                          </span>
                        )}
                      </div>
                    </div>
                  </motion.div>
                )
              })}
            </div>
          </div>
        ))}
      </div>

      {/* Add Custom User Task Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-xs flex items-center justify-center p-4">
          <motion.div
            initial={{ scale: 0.95, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            className="bg-white rounded-2xl max-w-md w-full p-6 space-y-4 shadow-xl border border-gray-100"
          >
            <div className="flex items-center justify-between border-b border-gray-100 pb-3">
              <h3 className="font-bold text-base text-gray-900 flex items-center gap-2">
                <Plus className="w-5 h-5 text-emerald-600" /> Add User-Specified Task / Milestone
              </h3>
              <button
                onClick={() => setShowAddModal(false)}
                className="p-1 text-gray-400 hover:text-gray-600 rounded-lg"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleAddCustomTask} className="space-y-3 text-xs">
              <div>
                <label className="label">Task Title / Milestone Name *</label>
                <input
                  type="text"
                  required
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  placeholder="e.g. Schedule VFS Student Visa Appointment"
                  className="input"
                />
              </div>

              <div>
                <label className="label">Target Month / Timeframe *</label>
                <input
                  type="text"
                  required
                  value={newTimeframe}
                  onChange={(e) => setNewTimeframe(e.target.value)}
                  placeholder="e.g. May – Jun 2026 or Oct 15, 2026"
                  className="input"
                />
              </div>

              <div>
                <label className="label">Roadmap Phase</label>
                <select
                  value={newPhase}
                  onChange={(e) => setNewPhase(e.target.value)}
                  className="input"
                >
                  <option value="1. Test Preparation & Profile Building">1. Test Preparation & Profile Building</option>
                  <option value="2. Document Preparation & Shortlisting">2. Document Preparation & Shortlisting</option>
                  <option value="3. Application Submission & Scholarships">3. Application Submission & Scholarships</option>
                  <option value="4. Admission Offer & Financial Proof">4. Admission Offer & Financial Proof</option>
                  <option value="5. Student Visa & Insurance">5. Student Visa & Insurance</option>
                  <option value="6. Pre-Departure & Travel">6. Pre-Departure & Travel</option>
                </select>
              </div>

              <div>
                <label className="label">Priority Level</label>
                <select
                  value={newPriority}
                  onChange={(e) => setNewPriority(e.target.value as any)}
                  className="input"
                >
                  <option value="critical">Critical (Must Do First)</option>
                  <option value="high">High Priority</option>
                  <option value="medium">Medium Priority</option>
                </select>
              </div>

              <div>
                <label className="label">Notes / Description</label>
                <textarea
                  rows={2}
                  value={newDesc}
                  onChange={(e) => setNewDesc(e.target.value)}
                  placeholder="Add custom notes, links, or instructions for this task..."
                  className="input resize-none"
                />
              </div>

              <div className="pt-3 flex items-center justify-end gap-2 border-t border-gray-100">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="btn-secondary text-xs px-4 py-2"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-xs transition-all shadow-sm"
                >
                  Save Custom Task
                </button>
              </div>
            </form>
          </motion.div>
        </div>
      )}
    </div>
  )
}
