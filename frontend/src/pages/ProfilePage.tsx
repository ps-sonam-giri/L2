import { useState, useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { profileApi } from '@/lib/api'
import toast from 'react-hot-toast'
import { Save, Upload, User, BookOpen, Globe, DollarSign, Briefcase, CheckCircle, Trash2, AlertTriangle, Loader2, X, Search, Plus, Sparkles } from 'lucide-react'
import { motion } from 'framer-motion'

export const TOP_POPULAR_COUNTRIES = [
  { name: 'United States', flag: '🇺🇸' },
  { name: 'United Kingdom', flag: '🇬🇧' },
  { name: 'Canada', flag: '🇨🇦' },
  { name: 'Australia', flag: '🇦🇺' },
  { name: 'Germany', flag: '🇩🇪' },
  { name: 'Ireland', flag: '🇮🇪' },
  { name: 'New Zealand', flag: '🇳🇿' },
  { name: 'France', flag: '🇫🇷' },
  { name: 'Netherlands', flag: '🇳🇱' },
  { name: 'Sweden', flag: '🇸🇪' },
  { name: 'Switzerland', flag: '🇨🇭' },
  { name: 'Singapore', flag: '🇸🇬' },
  { name: 'Japan', flag: '🇯🇵' },
  { name: 'South Korea', flag: '🇰🇷' },
  { name: 'Italy', flag: '🇮🇹' },
  { name: 'Spain', flag: '🇪🇸' },
  { name: 'United Arab Emirates', flag: '🇦🇪' },
  { name: 'Finland', flag: '🇫🇮' },
  { name: 'Norway', flag: '🇳🇴' },
  { name: 'Denmark', flag: '🇩🇰' },
  { name: 'Austria', flag: '🇦🇹' },
  { name: 'Belgium', flag: '🇧🇪' },
  { name: 'Poland', flag: '🇵🇱' },
  { name: 'Hungary', flag: '🇭🇺' },
  { name: 'Czech Republic', flag: '🇨🇿' },
  { name: 'Malaysia', flag: '🇲🇾' },
  { name: 'China', flag: '🇨🇳' },
  { name: 'Hong Kong', flag: '🇭🇰' },
  { name: 'Taiwan', flag: '🇹🇼' },
]

export const ALL_WORLD_COUNTRIES = [
  'Afghanistan', 'Albania', 'Algeria', 'Andorra', 'Angola', 'Antigua and Barbuda', 'Argentina', 'Armenia', 'Australia', 'Austria',
  'Azerbaijan', 'Bahamas', 'Bahrain', 'Bangladesh', 'Barbados', 'Belarus', 'Belgium', 'Belize', 'Benin', 'Bhutan',
  'Bolivia', 'Bosnia and Herzegovina', 'Botswana', 'Brazil', 'Brunei', 'Bulgaria', 'Burkina Faso', 'Burundi', 'Cambodia', 'Cameroon',
  'Canada', 'Cape Verde', 'Central African Republic', 'Chad', 'Chile', 'China', 'Colombia', 'Comoros', 'Congo', 'Costa Rica',
  'Croatia', 'Cuba', 'Cyprus', 'Czech Republic', 'Denmark', 'Djibouti', 'Dominica', 'Dominican Republic', 'Ecuador', 'Egypt',
  'El Salvador', 'Equatorial Guinea', 'Eritrea', 'Estonia', 'Eswatini', 'Ethiopia', 'Fiji', 'Finland', 'France', 'Gabon',
  'Gambia', 'Georgia', 'Germany', 'Ghana', 'Greece', 'Grenada', 'Guatemala', 'Guinea', 'Guinea-Bissau', 'Guyana',
  'Haiti', 'Honduras', 'Hong Kong', 'Hungary', 'Iceland', 'India', 'Indonesia', 'Iran', 'Iraq', 'Ireland',
  'Israel', 'Italy', 'Ivory Coast', 'Jamaica', 'Japan', 'Jordan', 'Kazakhstan', 'Kenya', 'Kiribati', 'Kuwait',
  'Kyrgyzstan', 'Laos', 'Latvia', 'Lebanon', 'Lesotho', 'Liberia', 'Libya', 'Liechtenstein', 'Lithuania', 'Luxembourg',
  'Madagascar', 'Malawi', 'Malaysia', 'Maldives', 'Mali', 'Malta', 'Marshall Islands', 'Mauritania', 'Mauritius', 'Mexico',
  'Micronesia', 'Moldova', 'Monaco', 'Mongolia', 'Montenegro', 'Morocco', 'Mozambique', 'Myanmar', 'Namibia', 'Nauru',
  'Nepal', 'Netherlands', 'New Zealand', 'Nicaragua', 'Niger', 'Nigeria', 'North Macedonia', 'Norway', 'Oman', 'Pakistan',
  'Palau', 'Palestine', 'Panama', 'Papua New Guinea', 'Paraguay', 'Peru', 'Philippines', 'Poland', 'Portugal', 'Qatar',
  'Romania', 'Russia', 'Rwanda', 'Saint Kitts and Nevis', 'Saint Lucia', 'Saint Vincent and the Grenadines', 'Samoa', 'San Marino', 'Sao Tome and Principe', 'Saudi Arabia',
  'Senegal', 'Serbia', 'Seychelles', 'Sierra Leone', 'Singapore', 'Slovakia', 'Slovenia', 'Solomon Islands', 'Somalia', 'South Africa',
  'South Korea', 'South Sudan', 'Spain', 'Sri Lanka', 'Sudan', 'Suriname', 'Sweden', 'Switzerland', 'Syria', 'Taiwan',
  'Tajikistan', 'Tanzania', 'Thailand', 'Timor-Leste', 'Togo', 'Tonga', 'Trinidad and Tobago', 'Tunisia', 'Turkey', 'Turkmenistan',
  'Tuvalu', 'Uganda', 'Ukraine', 'United Arab Emirates', 'United Kingdom', 'United States', 'Uruguay', 'Uzbekistan', 'Vanuatu', 'Vatican City',
  'Venezuela', 'Vietnam', 'Yemen', 'Zambia', 'Zimbabwe'
]

const NUMBER_FIELDS = [
  'class_12_percentage', 'class_10_percentage', 'sat_score', 'act_score',
  'cgpa', 'cgpa_scale', 'backlogs', 'graduation_year',
  'ielts_score', 'toefl_score', 'gre_score', 'gmat_score',
  'total_budget_usd', 'work_experience_years',
]

/** Calculate 6-Pillar Evaluation Matrix Scores based on profile mode */
function calculateEvaluationMatrix(profile: any) {
  const profileType = profile?.profile_type || 'undergraduate'
  
  if (profileType === 'undergraduate') {
    // 1. Class 12 Board Score (25%)
    const c12Val = profile?.class_12_percentage
    const hasC12 = c12Val !== null && c12Val !== undefined && c12Val !== ''
    const normC12 = hasC12 ? Math.min(100, Math.round(Number(c12Val))) : 0
    const c12Status = !hasC12 ? 'Not Provided' : normC12 >= 85 ? 'Outstanding' : 'Competitive'

    // 2. Exam Readiness Index (20%)
    const ieltsVal = profile?.ielts_score
    const satVal = profile?.sat_score
    const hasIelts = ieltsVal !== null && ieltsVal !== undefined && ieltsVal !== ''
    const hasSat = satVal !== null && satVal !== undefined && satVal !== ''
    let examScore = 0
    if (hasIelts && hasSat) {
      examScore = Math.min(100, Math.round(((Number(ieltsVal) / 9) * 50) + ((Number(satVal) / 1600) * 50)))
    } else if (hasIelts) {
      examScore = Math.min(100, Math.round((Number(ieltsVal) / 9) * 100))
    } else if (hasSat) {
      examScore = Math.min(100, Math.round((Number(satVal) / 1600) * 100))
    }
    const examStatus = (!hasIelts && !hasSat) ? 'Not Provided' : examScore >= 80 ? 'Target Met' : 'Average'

    // 3. Financial Coverage (20%)
    const budgetVal = profile?.total_budget_usd
    const hasBudget = budgetVal !== null && budgetVal !== undefined && budgetVal !== ''
    const budget = hasBudget ? Number(budgetVal) : 0
    const finScore = !hasBudget ? 0 : budget >= 40000 ? 95 : budget >= 25000 ? 85 : 70
    const finStatus = !hasBudget ? 'Not Provided' : finScore >= 80 ? 'Adequate' : 'Partial'

    // 4. Stream Alignment (15%)
    const streamVal = profile?.class_12_stream
    const hasStream = Boolean(streamVal && String(streamVal).trim())
    const streamScore = hasStream ? 90 : 0
    const streamStatus = hasStream ? 'Matched' : 'Not Provided'

    // 5. Document Readiness (10%)
    const docCount = profile?.documents ? Object.keys(profile.documents).length : 0
    const docScore = docCount >= 2 ? 90 : docCount === 1 ? 60 : 0
    const docStatus = docCount >= 2 ? 'Verified' : docCount === 1 ? 'In Progress' : 'Not Uploaded'

    // 6. Intake Timeline (10%)
    const intakeVal = profile?.target_intake
    const hasIntake = Boolean(intakeVal && String(intakeVal).trim())
    const timelineScore = hasIntake ? 90 : 0
    const timelineStatus = hasIntake ? 'On Track' : 'Not Set'

    const overallScore = Math.round(
      (normC12 * 0.25) +
      (examScore * 0.20) +
      (finScore * 0.20) +
      (streamScore * 0.15) +
      (docScore * 0.10) +
      (timelineScore * 0.10)
    )

    return {
      overallScore,
      pillars: [
        { name: 'Class 12th Board Score', weight: '25%', score: normC12, status: c12Status },
        { name: 'Exam Readiness (SAT/IELTS)', weight: '20%', score: examScore, status: examStatus },
        { name: 'Financial Coverage Viability', weight: '20%', score: finScore, status: finStatus },
        { name: 'High School Stream Alignment', weight: '15%', score: streamScore, status: streamStatus },
        { name: 'Document Readiness (Transcripts)', weight: '10%', score: docScore, status: docStatus },
        { name: 'UCAS / CommonApp Timeline', weight: '10%', score: timelineScore, status: timelineStatus },
      ]
    }
  } else {
    // Postgraduate Mode
    const cgpaVal = profile?.cgpa
    const hasCgpa = cgpaVal !== null && cgpaVal !== undefined && cgpaVal !== ''
    const scale = Number(profile?.cgpa_scale || 10)
    const normCgpa = hasCgpa ? Math.min(100, Math.round((Number(cgpaVal) / scale) * 100)) : 0
    const cgpaStatus = !hasCgpa ? 'Not Provided' : normCgpa >= 80 ? 'Strong' : 'Average'

    const ieltsVal = profile?.ielts_score
    const greVal = profile?.gre_score
    const hasIelts = ieltsVal !== null && ieltsVal !== undefined && ieltsVal !== ''
    const hasGre = greVal !== null && greVal !== undefined && greVal !== ''
    let examScore = 0
    if (hasIelts && hasGre) {
      examScore = Math.min(100, Math.round(((Number(ieltsVal) / 9) * 50) + ((Number(greVal) / 340) * 50)))
    } else if (hasIelts) {
      examScore = Math.min(100, Math.round((Number(ieltsVal) / 9) * 100))
    } else if (hasGre) {
      examScore = Math.min(100, Math.round((Number(greVal) / 340) * 100))
    }
    const examStatus = (!hasIelts && !hasGre) ? 'Not Provided' : examScore >= 80 ? 'Competitive' : 'Target'

    const budgetVal = profile?.total_budget_usd
    const hasBudget = budgetVal !== null && budgetVal !== undefined && budgetVal !== ''
    const budget = hasBudget ? Number(budgetVal) : 0
    const finScore = !hasBudget ? 0 : budget >= 40000 ? 95 : budget >= 25000 ? 85 : 70
    const finStatus = !hasBudget ? 'Not Provided' : finScore >= 80 ? 'Adequate' : 'Partial'

    const expVal = profile?.work_experience_years
    const hasExp = expVal !== null && expVal !== undefined && expVal !== ''
    const exp = hasExp ? Number(expVal) : 0
    const expScore = !hasExp ? 0 : exp >= 3 ? 95 : exp >= 1 ? 85 : 70
    const expStatus = !hasExp ? 'Not Provided' : expScore >= 80 ? 'Solid' : 'Developing'

    const docCount = profile?.documents ? Object.keys(profile.documents).length : 0
    const docScore = docCount >= 2 ? 90 : docCount === 1 ? 60 : 0
    const docStatus = docCount >= 2 ? 'Complete' : docCount === 1 ? 'In Progress' : 'Not Uploaded'

    const intakeVal = profile?.target_intake
    const hasIntake = Boolean(intakeVal && String(intakeVal).trim())
    const timelineScore = hasIntake ? 90 : 0
    const timelineStatus = hasIntake ? 'On Track' : 'Not Set'

    const overallScore = Math.round(
      (normCgpa * 0.25) +
      (examScore * 0.20) +
      (finScore * 0.20) +
      (expScore * 0.15) +
      (docScore * 0.10) +
      (timelineScore * 0.10)
    )

    return {
      overallScore,
      pillars: [
        { name: 'Academic Competitiveness', weight: '25%', score: normCgpa, status: cgpaStatus },
        { name: 'Exam Readiness Index (IELTS/GRE)', weight: '20%', score: examScore, status: examStatus },
        { name: 'Financial Coverage Viability', weight: '20%', score: finScore, status: finStatus },
        { name: 'Work & Research Strength', weight: '15%', score: expScore, status: expStatus },
        { name: 'Document Readiness (SOP/LOR)', weight: '10%', score: docScore, status: docStatus },
        { name: 'Intake Timeline Feasibility', weight: '10%', score: timelineScore, status: timelineStatus },
      ]
    }
  }
}

export default function ProfilePage() {
  const qc = useQueryClient()
  const [profileType, setProfileType] = useState<'undergraduate' | 'postgraduate'>('undergraduate')
  const [hasSelectedDegree, setHasSelectedDegree] = useState<boolean>(false)
  const [selectedCountries, setSelectedCountries] = useState<string[]>([])
  const [saved, setSaved] = useState(false)
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false)

  // Separate Query per profileType - completely isolates Graduation vs Master's saved data
  const { data: profile, isLoading } = useQuery({
    queryKey: ['profile', profileType],
    queryFn: () => profileApi.get(profileType).then((r: any) => r.data).catch(() => null),
    retry: false,
    enabled: hasSelectedDegree,
  })

  const { register, handleSubmit, reset, setValue } = useForm()

  // Populate form and countries whenever profile loads or profileType changes
  useEffect(() => {
    if (profile) {
      const cleanProfile = { ...profile }
      if (profileType === 'undergraduate') {
        delete cleanProfile.cgpa
        delete cleanProfile.cgpa_scale
        delete cleanProfile.degree
        delete cleanProfile.specialization
        delete cleanProfile.backlogs
        delete cleanProfile.gre_score
        delete cleanProfile.gmat_score
        delete cleanProfile.work_experience_years
        delete cleanProfile.work_description
      } else {
        delete cleanProfile.class_12_percentage
        delete cleanProfile.class_12_stream
        delete cleanProfile.class_10_percentage
        delete cleanProfile.sat_score
        delete cleanProfile.act_score
      }
      reset(cleanProfile)
      setSelectedCountries(profile.preferred_countries || [])
    } else {
      // Clean default form values for fresh profile type
      reset({
        profile_type: profileType,
        class_12_percentage: '', class_12_stream: '', class_10_percentage: '',
        sat_score: '', act_score: '', cgpa: '', cgpa_scale: 10, degree: '', specialization: '', graduation_year: '', backlogs: '', university_name: '',
        ielts_score: '', toefl_score: '', gre_score: '', gmat_score: '', course_interest: '', target_intake: '', career_goal: '',
        total_budget_usd: '', financial_background: '', work_experience_years: '', work_description: ''
      })
      setSelectedCountries([])
    }
  }, [profile, profileType, reset])

  const toggleCountry = (c: string) => {
    setSelectedCountries(prev =>
      prev.includes(c) ? prev.filter(x => x !== c) : [...prev, c]
    )
  }

  const [pendingSwitchType, setPendingSwitchType] = useState<'undergraduate' | 'postgraduate' | null>(null)
  const [showSwitchModal, setShowSwitchModal] = useState<boolean>(false)

  const handleProfileTypeChange = (type: 'undergraduate' | 'postgraduate') => {
    setProfileType(type)
    setHasSelectedDegree(true)
    setValue('profile_type', type)
  }

  const requestProfileSwitch = (targetType: 'undergraduate' | 'postgraduate') => {
    if (targetType === profileType && hasSelectedDegree) return

    // If current profile has saved data, ask user to confirm deletion before switching
    if (profile && (profile.class_12_percentage || profile.cgpa || profile.course_interest || profile.total_budget_usd)) {
      setPendingSwitchType(targetType)
      setShowSwitchModal(true)
    } else {
      handleProfileTypeChange(targetType)
    }
  }

  const confirmDeleteAndSwitch = async () => {
    if (!pendingSwitchType) return
    try {
      await profileApi.delete(profileType)
      toast.success(`Previous ${profileType === 'undergraduate' ? 'Graduation (12th Pass)' : 'Postgraduate (Master\'s)'} profile deleted to prevent data collision!`)
    } catch {
      // Ignore if not found
    }
    qc.invalidateQueries({ queryKey: ['profile', profileType] })
    qc.invalidateQueries({ queryKey: ['profile', pendingSwitchType] })

    handleProfileTypeChange(pendingSwitchType)
    setShowSwitchModal(false)
    setPendingSwitchType(null)
  }

  const mutation = useMutation({
    mutationFn: async (raw: any) => {
      const clean: Record<string, any> = {}
      for (const [key, val] of Object.entries(raw)) {
        if (val === '' || val === undefined) {
          clean[key] = null
        } else if (NUMBER_FIELDS.includes(key)) {
          const n = Number(val)
          clean[key] = isNaN(n) ? null : n
        } else {
          clean[key] = val
        }
      }
      clean.profile_type = profileType
      clean.preferred_countries = selectedCountries

      // Strip cross-profile fields to guarantee zero form state contamination
      if (profileType === 'undergraduate') {
        delete clean.cgpa
        delete clean.cgpa_scale
        delete clean.degree
        delete clean.specialization
        delete clean.backlogs
        delete clean.gre_score
        delete clean.gmat_score
        delete clean.work_experience_years
        delete clean.work_description
      } else {
        delete clean.class_12_percentage
        delete clean.class_12_stream
        delete clean.class_10_percentage
        delete clean.sat_score
        delete clean.act_score
      }

      return profile ? profileApi.update(clean) : profileApi.create(clean)
    },
    onSuccess: (res) => {
      toast.success(`${profileType === 'undergraduate' ? 'Graduation (12th Pass)' : 'Postgraduate (Master/PhD)'} Profile saved separately!`)
      setSaved(true)
      setTimeout(() => setSaved(false), 3000)
      qc.invalidateQueries({ queryKey: ['profile', profileType] })
      reset(res.data)
    },
    onError: (err: any) => {
      const detail = err?.response?.data?.detail
      toast.error('Save failed: ' + (Array.isArray(detail) ? detail[0]?.msg : detail || err.message))
    },
  })

  const deleteMutation = useMutation({
    mutationFn: () => profileApi.delete(profileType),
    onSuccess: () => {
      toast.success(`${profileType === 'undergraduate' ? 'Undergraduate' : 'Postgraduate'} profile deleted!`)
      setShowDeleteConfirm(false)
      setSelectedCountries([])
      reset({
        profile_type: profileType, class_12_percentage: '', class_12_stream: '', class_10_percentage: '',
        sat_score: '', act_score: '', cgpa: '', cgpa_scale: 10, degree: '', specialization: '', graduation_year: '', backlogs: '', university_name: '',
        ielts_score: '', toefl_score: '', gre_score: '', gmat_score: '', course_interest: '', target_intake: '', career_goal: '',
        total_budget_usd: '', financial_background: '', work_experience_years: '', work_description: ''
      })
      qc.invalidateQueries({ queryKey: ['profile', profileType] })
    },
    onError: (err: any) => {
      toast.error('Could not delete profile: ' + (err?.response?.data?.detail || err.message))
    },
  })

  const handleDocUpload = async (docType: string, file: File) => {
    try {
      const res: any = await profileApi.uploadDocument(docType, file, profileType)
      const ver = res.data?.verification
      if (ver?.is_verified === false || ver?.verification_error) {
        toast.error(ver.verification_error || `Document verification failed for ${docType.toUpperCase()}`)
      } else if (ver?.message) {
        toast.success(`[${docType.toUpperCase()}] ${ver.message}`)
      } else {
        toast.success(`${docType.toUpperCase()} uploaded & verified!`)
      }
      qc.invalidateQueries({ queryKey: ['profile', profileType] })
    } catch {
      toast.error('Document upload failed')
    }
  }

  // ── INITIAL ONBOARDING DEGREE CHOICE SCREEN ──────────────────────────────
  if (!hasSelectedDegree) {
    return (
      <div className="max-w-2xl mx-auto space-y-8 py-6">
        <div className="text-center space-y-3">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-brand-50 text-brand-600 text-xs font-bold border border-brand-200 shadow-2xs">
            <Sparkles className="w-4 h-4 text-amber-500" /> Welcome to EduPilot AI Profile Engine
          </div>
          <h1 className="text-3xl font-extrabold text-slate-900 tracking-tight">Select Your Degree Target Path</h1>
          <p className="text-slate-500 text-sm max-w-lg mx-auto">
            Choose your study goal to create and save a dedicated academic profile tailored for abroad admissions.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {/* Card 1: Undergraduate / 12th Pass Graduation */}
          <motion.div
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            onClick={() => requestProfileSwitch('undergraduate')}
            className="p-6 bg-white rounded-3xl border-2 border-brand-200 hover:border-brand-500 shadow-lg hover:shadow-xl cursor-pointer transition-all flex flex-col justify-between space-y-5 group relative overflow-hidden"
          >
            <div className="absolute top-0 right-0 w-24 h-24 bg-brand-50 rounded-bl-full -z-0 transition-all group-hover:scale-110" />
            <div className="space-y-4 relative z-10">
              <div className="w-14 h-14 rounded-2xl bg-brand-500 text-white flex items-center justify-center shadow-md">
                <BookOpen className="w-7 h-7" />
              </div>
              <div>
                <span className="text-[11px] font-extrabold text-brand-600 uppercase tracking-wider bg-brand-50 px-2.5 py-0.5 rounded-md border border-brand-100">
                  Senior Secondary / 12th Pass
                </span>
                <h3 className="text-xl font-bold text-slate-900 mt-2">Undergraduate Graduation</h3>
                <p className="text-xs text-slate-500 mt-1 leading-relaxed">
                  For Class 12th Board pass-outs planning to pursue a Bachelor's Degree (BSc, BBA, BEng, BA) abroad.
                </p>
              </div>
            </div>

            <div className="pt-2 border-t border-slate-100 relative z-10">
              <ul className="text-xs text-slate-600 space-y-1.5">
                <li className="flex items-center gap-1.5">
                  <CheckCircle className="w-3.5 h-3.5 text-emerald-500" /> Class 12 Board Marks (%) & Stream
                </li>
                <li className="flex items-center gap-1.5">
                  <CheckCircle className="w-3.5 h-3.5 text-emerald-500" /> SAT / ACT & IELTS Scores
                </li>
                <li className="flex items-center gap-1.5">
                  <CheckCircle className="w-3.5 h-3.5 text-emerald-500" /> UCAS / CommonApp Timelines
                </li>
              </ul>
              <button type="button" className="btn-primary w-full mt-4 text-xs py-2.5">
                Build Graduation Profile →
              </button>
            </div>
          </motion.div>

          {/* Card 2: Postgraduate / Master's & PhD */}
          <motion.div
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            onClick={() => requestProfileSwitch('postgraduate')}
            className="p-6 bg-white rounded-3xl border-2 border-indigo-200 hover:border-indigo-500 shadow-lg hover:shadow-xl cursor-pointer transition-all flex flex-col justify-between space-y-5 group relative overflow-hidden"
          >
            <div className="absolute top-0 right-0 w-24 h-24 bg-indigo-50 rounded-bl-full -z-0 transition-all group-hover:scale-110" />
            <div className="space-y-4 relative z-10">
              <div className="w-14 h-14 rounded-2xl bg-indigo-600 text-white flex items-center justify-center shadow-md">
                <User className="w-7 h-7" />
              </div>
              <div>
                <span className="text-[11px] font-extrabold text-indigo-600 uppercase tracking-wider bg-indigo-50 px-2.5 py-0.5 rounded-md border border-indigo-100">
                  Bachelor Degree Holders
                </span>
                <h3 className="text-xl font-bold text-slate-900 mt-2">Postgraduate (Master's & PhD)</h3>
                <p className="text-xs text-slate-500 mt-1 leading-relaxed">
                  For university graduates planning to pursue a Master's Degree (MSc, MBA, MS) or PhD abroad.
                </p>
              </div>
            </div>

            <div className="pt-2 border-t border-slate-100 relative z-10">
              <ul className="text-xs text-slate-600 space-y-1.5">
                <li className="flex items-center gap-1.5">
                  <CheckCircle className="w-3.5 h-3.5 text-indigo-500" /> Bachelor CGPA & Backlogs
                </li>
                <li className="flex items-center gap-1.5">
                  <CheckCircle className="w-3.5 h-3.5 text-indigo-500" /> GRE / GMAT & IELTS Scores
                </li>
                <li className="flex items-center gap-1.5">
                  <CheckCircle className="w-3.5 h-3.5 text-indigo-500" /> Work Experience & SOP/LOR
                </li>
              </ul>
              <button type="button" className="btn-primary bg-indigo-600 hover:bg-indigo-700 w-full mt-4 text-xs py-2.5">
                Build Master's / PhD Profile →
              </button>
            </div>
          </motion.div>
        </div>
      </div>
    )
  }

  if (isLoading) return (
    <div className="flex items-center justify-center h-40">
      <div className="animate-spin w-8 h-8 border-2 border-brand-500 border-t-transparent rounded-full" />
    </div>
  )

  const matrix = calculateEvaluationMatrix({ ...profile, profile_type: profileType })

  return (
    <div className="max-w-3xl space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 bg-gradient-to-r from-slate-900 to-brand-950 p-5 rounded-3xl text-white shadow-md">
        <div>
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white/10 text-brand-300 text-xs font-bold mb-1.5 border border-white/10">
            {profileType === 'undergraduate' ? '🎓 Active Mode: Graduation (Class 12th Pass)' : '🔬 Active Mode: Postgraduate (Master / PhD)'}
          </div>
          <h1 className="text-2xl font-extrabold tracking-tight text-white">
            {profileType === 'undergraduate' ? 'Undergraduate Graduation Profile' : 'Postgraduate (Master\'s & PhD) Profile'}
          </h1>
          <p className="text-slate-300 text-xs mt-1">
            {profileType === 'undergraduate'
              ? 'Tailored specifically for Class 12th Board graduates applying for Bachelor degrees abroad'
              : 'Tailored specifically for university graduates applying for Master\'s & PhD programs abroad'}
          </p>
        </div>

        <button
          type="button"
          onClick={() => requestProfileSwitch(profileType === 'undergraduate' ? 'postgraduate' : 'undergraduate')}
          className="px-3.5 py-2 rounded-xl bg-white/10 hover:bg-white/20 text-white text-xs font-semibold border border-white/20 transition-all shrink-0 flex items-center gap-1.5 self-start sm:self-center"
        >
          <span>🔄 Switch to {profileType === 'undergraduate' ? 'Master\'s & PhD' : 'Graduation (12th Pass)'}</span>
        </button>
      </div>

      {/* AI Candidate Evaluation Matrix Scorecard */}
      <div className="card space-y-4 border-brand-100 bg-gradient-to-br from-white via-brand-50/10 to-indigo-50/20 shadow-sm">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 border-b border-slate-100 pb-3">
          <div>
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <CheckCircle className="w-5 h-5 text-brand-500" /> AI Candidate Evaluation Matrix ({profileType === 'undergraduate' ? 'Bachelor Degree Target' : 'Master / PhD Target'})
            </h2>
            <p className="text-xs text-slate-500">6-pillar weighted index for university admission competitiveness</p>
          </div>
          <div className="px-3.5 py-1.5 rounded-full bg-brand-500 text-white text-xs font-bold shadow-xs shrink-0 self-start sm:self-auto">
            Profile Score: {matrix.overallScore} / 100
          </div>
        </div>

        {/* 6 Pillar Progress Bars */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-1">
          {matrix.pillars.map((p, idx) => (
            <div key={idx} className="p-3 bg-white rounded-xl border border-slate-100 space-y-1.5">
              <div className="flex items-center justify-between text-xs">
                <span className="font-semibold text-slate-800">{p.name} <span className="text-[10px] text-slate-400">({p.weight})</span></span>
                <span className="font-bold text-brand-600">{p.score}%</span>
              </div>
              <div className="w-full bg-slate-100 rounded-full h-2 overflow-hidden">
                <div className="bg-gradient-to-r from-brand-500 to-indigo-600 h-2 rounded-full transition-all duration-500" style={{ width: `${p.score}%` }} />
              </div>
              <div className="flex items-center justify-between text-[11px]">
                <span className="text-slate-400">Status</span>
                <span className="font-semibold text-emerald-600 bg-emerald-50 px-2 py-0.5 rounded-full border border-emerald-200/60">{p.status}</span>
              </div>
            </div>
          ))}
        </div>
      </div>

      <form onSubmit={handleSubmit(d => mutation.mutate(d))} className="space-y-6">

        {/* DYNAMIC ACADEMIC SECTION */}
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="card">
          <div className="flex items-center gap-3 mb-5">
            <div className="w-9 h-9 rounded-xl gradient-bg flex items-center justify-center">
              <BookOpen className="w-5 h-5 text-white" />
            </div>
            <h2 className="font-semibold text-gray-900">
              {profileType === 'undergraduate' ? 'Senior Secondary (Class 12th) & School Academics' : 'University & Bachelor Academic Background'}
            </h2>
          </div>

          {profileType === 'undergraduate' ? (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="label">Class 12th Board Score (%)</label>
                <input {...register('class_12_percentage')} type="number" step="0.1" placeholder="88.5" className="input" />
              </div>
              <div>
                <label className="label">Board Academic Stream</label>
                <select {...register('class_12_stream')} className="input">
                  <option value="">Select Stream</option>
                  <option value="Science (PCM)">Science (PCM - Physics, Chemistry, Math)</option>
                  <option value="Science (PCB)">Science (PCB - Physics, Chemistry, Biology)</option>
                  <option value="Commerce with Maths">Commerce with Maths</option>
                  <option value="Commerce without Maths">Commerce without Maths</option>
                  <option value="Arts / Humanities">Arts / Humanities</option>
                  <option value="IB Diploma / Cambridge A-Levels">IB Diploma / Cambridge A-Levels</option>
                </select>
              </div>
              <div>
                <label className="label">Class 10th Score (%)</label>
                <input {...register('class_10_percentage')} type="number" step="0.1" placeholder="90.0" className="input" />
              </div>
              <div>
                <label className="label">School Name & Board</label>
                <input {...register('university_name')} placeholder="DPS / Kendriya Vidyalaya / CBSE Board" className="input" />
              </div>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="label">CGPA</label>
                <input {...register('cgpa')} type="number" step="0.01" placeholder="8.5" className="input" />
              </div>
              <div>
                <label className="label">CGPA Scale</label>
                <select {...register('cgpa_scale')} className="input">
                  <option value={10}>Out of 10</option>
                  <option value={4}>Out of 4</option>
                </select>
              </div>
              <div>
                <label className="label">Bachelor Degree</label>
                <input {...register('degree')} placeholder="B.Tech / BSc / BBA" className="input" />
              </div>
              <div>
                <label className="label">Specialization</label>
                <input {...register('specialization')} placeholder="Computer Science / Finance" className="input" />
              </div>
              <div>
                <label className="label">Graduation Year</label>
                <input {...register('graduation_year')} type="number" placeholder="2024" className="input" />
              </div>
              <div>
                <label className="label">Backlogs</label>
                <input {...register('backlogs')} type="number" placeholder="0" className="input" />
              </div>
              <div className="md:col-span-2">
                <label className="label">University / College</label>
                <input {...register('university_name')} placeholder="IIT Bombay / VIT / Delhi University" className="input" />
              </div>
            </div>
          )}
        </motion.div>

        {/* DYNAMIC TEST SCORES SECTION */}
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.05 }} className="card">
          <div className="flex items-center gap-3 mb-5">
            <div className="w-9 h-9 rounded-xl gradient-bg flex items-center justify-center">
              <User className="w-5 h-5 text-white" />
            </div>
            <h2 className="font-semibold text-gray-900">Standardized Test & English Scores</h2>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div>
              <label className="label">IELTS Score</label>
              <input {...register('ielts_score')} type="number" step="0.5" placeholder="7.0" className="input" />
            </div>
            <div>
              <label className="label">TOEFL Score</label>
              <input {...register('toefl_score')} type="number" placeholder="95" className="input" />
            </div>

            {profileType === 'undergraduate' ? (
              <>
                <div>
                  <label className="label">SAT Score (400-1600)</label>
                  <input {...register('sat_score')} type="number" placeholder="1380" className="input" />
                </div>
                <div>
                  <label className="label">ACT Score (1-36)</label>
                  <input {...register('act_score')} type="number" placeholder="30" className="input" />
                </div>
              </>
            ) : (
              <>
                <div>
                  <label className="label">GRE Score</label>
                  <input {...register('gre_score')} type="number" placeholder="315" className="input" />
                </div>
                <div>
                  <label className="label">GMAT Score</label>
                  <input {...register('gmat_score')} type="number" placeholder="680" className="input" />
                </div>
              </>
            )}
          </div>
        </motion.div>

        {/* Study Preferences */}
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }} className="card">
          <div className="flex items-center gap-3 mb-5">
            <div className="w-9 h-9 rounded-xl gradient-bg flex items-center justify-center">
              <Globe className="w-5 h-5 text-white" />
            </div>
            <h2 className="font-semibold text-gray-900">Study Preferences & Target Course</h2>
          </div>
          <div className="space-y-4">
            <div className="p-4 bg-gradient-to-r from-brand-50/80 to-indigo-50/80 rounded-2xl border border-brand-100/80 space-y-1">
              <div className="flex items-center gap-2 font-semibold text-brand-900 text-sm">
                <Sparkles className="w-4 h-4 text-brand-600" />
                <span>🤖 AI Copilot Dynamic Destination Matching</span>
              </div>
              <p className="text-xs text-slate-600 leading-relaxed">
                Preferred country selection is automatically handled by the <strong>AI Copilot</strong>. The AI dynamically evaluates top global study destinations (USA, UK, Germany, Canada, Australia, Ireland, etc.) and recommends the best-suited countries matching your academic eligibility, annual budget, and visa compliance requirements.
              </p>
            </div>

            <div className="grid md:grid-cols-2 gap-4">
              <div>
                <label className="label">{profileType === 'undergraduate' ? 'Target Bachelor Degree' : 'Target Master / Course'}</label>
                <input
                  {...register('course_interest')}
                  placeholder={profileType === 'undergraduate' ? "BSc Computer Science / BBA / BEng" : "MSc Data Science / MBA"}
                  className="input"
                />
              </div>
              <div>
                <label className="label">Target Intake</label>
                <select {...register('target_intake')} className="input">
                  <option value="">Select intake</option>
                  {Array.from({ length: (2090 - 2025) * 2 + 2 }, (_, i) => {
                    const year = 2025 + Math.floor(i / 2)
                    const season = i % 2 === 0 ? 'Fall' : 'Spring'
                    return `${season} ${year}`
                  }).map(v => <option key={v} value={v}>{v}</option>)}
                </select>
              </div>
            </div>
            <div>
              <label className="label">Career Goal</label>
              <textarea {...register('career_goal')} rows={2}
                placeholder="e.g. Software engineer in AI, financial analyst, biomedical researcher..."
                className="input resize-none" />
            </div>
          </div>
        </motion.div>

        {/* Financial */}
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.15 }} className="card">
          <div className="flex items-center gap-3 mb-5">
            <div className="w-9 h-9 rounded-xl gradient-bg flex items-center justify-center">
              <DollarSign className="w-5 h-5 text-white" />
            </div>
            <h2 className="font-semibold text-gray-900">Financial Background</h2>
          </div>
          <div className="grid md:grid-cols-2 gap-4">
            <div>
              <label className="label">Total Budget (USD)</label>
              <input {...register('total_budget_usd')} type="number" placeholder="60000" className="input" />
              <p className="text-xs text-gray-400 mt-1">Total budget allocation for degree duration</p>
            </div>
            <div>
              <label className="label">Funding Source</label>
              <select {...register('financial_background')} className="input">
                <option value="">Select source</option>
                <option value="self_funded">Self Funded / Family</option>
                <option value="education_loan">Education Loan</option>
                <option value="partial_scholarship">Partial Scholarship</option>
                <option value="full_scholarship">Seeking Full Scholarship</option>
              </select>
            </div>
          </div>
        </motion.div>

        {/* Documents Verification with STRICT ERROR DETECTION */}
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.25 }} className="card space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-xl gradient-bg flex items-center justify-center">
                <Upload className="w-5 h-5 text-white" />
              </div>
              <div>
                <h2 className="font-semibold text-gray-900">Documents Verification & Fraud/Error Detection</h2>
                <p className="text-xs text-gray-500">Upload Marksheets, SAT Scorecard, IELTS, or LOR for automated validation</p>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            {(profileType === 'undergraduate'
              ? ['class_12_marksheet', 'class_10_marksheet', 'sat_scorecard', 'ielts', 'sop', 'lor'] as const
              : ['marksheet', 'ielts', 'resume', 'sop', 'lor'] as const
            ).map(type => {
              const docInfo = profile?.documents?.[type]
              const isVerified = typeof docInfo === 'object' ? docInfo?.verified : Boolean(docInfo)
              const hasError = typeof docInfo === 'object' && docInfo?.verification_error
              const errorMsg = typeof docInfo === 'object' ? docInfo?.verification_error : null
              const insights = typeof docInfo === 'object' ? docInfo?.extracted_insights : null

              return (
                <div key={type} className="flex flex-col gap-1">
                  <label
                    className={`flex flex-col items-center gap-2 p-3.5 border-2 border-dashed rounded-xl cursor-pointer transition-all text-center relative ${
                      hasError
                        ? 'border-red-400 bg-red-50/70 hover:bg-red-100/60'
                        : isVerified 
                          ? 'border-emerald-300 bg-emerald-50/40 hover:bg-emerald-50' 
                          : 'border-gray-200 hover:border-brand-500 hover:bg-brand-50'
                    }`}>
                    {hasError ? (
                      <AlertTriangle className="w-5 h-5 text-red-600 animate-bounce" />
                    ) : isVerified ? (
                      <CheckCircle className="w-5 h-5 text-emerald-600" />
                    ) : (
                      <Upload className="w-5 h-5 text-gray-400" />
                    )}

                    <div className="flex items-center gap-1">
                      <span className="text-[11px] font-bold text-gray-800 uppercase tracking-tight">
                        {type.replace(/_/g, ' ')}
                      </span>
                    </div>

                    <span className="text-[10px] text-gray-400">PDF / DOCX</span>

                    {hasError ? (
                      <span className="text-[9px] font-bold text-red-700 bg-red-100 px-2 py-0.5 rounded-full">
                        ❌ Verification Failed
                      </span>
                    ) : isVerified ? (
                      <span className="text-[9px] font-bold text-emerald-700 bg-emerald-100 px-2 py-0.5 rounded-full">
                        ✓ Verified
                      </span>
                    ) : null}

                    {insights?.score_extracted && (
                      <span className="text-[9px] font-bold text-brand-700 bg-brand-50 px-2 py-0.5 rounded-full border border-brand-200">
                        Score: {insights.score_extracted}
                      </span>
                    )}

                    <input type="file" accept=".pdf,.docx,.doc,.txt" className="hidden"
                      onChange={e => e.target.files?.[0] && handleDocUpload(type, e.target.files[0])} />
                  </label>

                  {/* Red Alert Box if verification error */}
                  {hasError && (
                    <div className="p-2 bg-red-100/90 border border-red-300 rounded-lg text-[10px] text-red-800 leading-tight flex items-start gap-1">
                      <AlertTriangle className="w-3 h-3 text-red-600 shrink-0 mt-0.5" />
                      <span>{errorMsg}</span>
                    </div>
                  )}
                </div>
              )
            })}
          </div>

          {profile?.documents && Object.keys(profile.documents).length > 0 && (
            <div className="p-3 bg-slate-50 rounded-xl border border-slate-200 space-y-1.5">
              <span className="text-xs font-semibold text-slate-700 flex items-center gap-1.5 mb-1">
                <CheckCircle className="w-4 h-4 text-emerald-600" /> Document Verification Overview:
              </span>
              <div className="flex flex-wrap gap-2">
                {Object.entries(profile.documents).map(([k, val]: [string, any]) => {
                  const statusMsg = typeof val === 'object' ? (val?.message || (val?.verified ? 'Verified' : 'Validation Error')) : 'Uploaded'
                  const isErr = typeof val === 'object' && val?.verification_error
                  return (
                    <div key={k} className={`text-xs px-3 py-1.5 rounded-lg border flex items-center gap-2 shadow-2xs ${
                      isErr ? 'bg-red-50 border-red-200 text-red-700' : 'bg-white border-slate-200 text-slate-700'
                    }`}>
                      <span className="font-semibold uppercase text-brand-600">{k.replace(/_/g, ' ')}:</span>
                      <span>{statusMsg}</span>
                    </div>
                  )
                })}
              </div>
            </div>
          )}
        </motion.div>

        {/* Save & Delete Profile Buttons */}
        <div className="flex items-center justify-between pt-2">
          {profile ? (
            <button
              type="button"
              onClick={() => setShowDeleteConfirm(true)}
              className="text-xs text-red-600 hover:text-red-800 font-semibold flex items-center gap-1.5 px-3 py-2 rounded-lg border border-red-200 hover:bg-red-50 transition-colors"
            >
              <Trash2 className="w-4 h-4 text-red-500" /> Delete Profile
            </button>
          ) : <div />}

          <button
            type="submit"
            disabled={mutation.isPending}
            className="btn-primary flex items-center gap-2"
          >
            {mutation.isPending
              ? <><Loader2 className="w-4 h-4 animate-spin" /> Saving...</>
              : saved
                ? <><CheckCircle className="w-4 h-4" /> Saved!</>
                : <><Save className="w-4 h-4" /> Save Profile</>}
          </button>
        </div>

      </form>

      {/* Profile Path Switch & Delete Confirmation Modal */}
      {showSwitchModal && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-4 z-50">
          <motion.div
            initial={{ scale: 0.95, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            className="bg-white rounded-3xl p-6 max-w-md w-full space-y-4 shadow-2xl border border-slate-100"
          >
            <div className="flex items-center gap-3">
              <div className="w-11 h-11 rounded-2xl bg-amber-100 text-amber-600 flex items-center justify-center shrink-0">
                <AlertTriangle className="w-6 h-6 text-amber-600" />
              </div>
              <div>
                <h3 className="font-bold text-slate-900 text-base">Delete Previous Profile & Switch Path?</h3>
                <p className="text-xs text-slate-500">Action required to prevent profile data collision</p>
              </div>
            </div>

            <div className="p-3.5 bg-amber-50/90 rounded-2xl border border-amber-200 text-xs text-amber-900 space-y-2 leading-relaxed">
              <p>
                You currently have an active <strong>{profileType === 'undergraduate' ? 'Graduation (Class 12th Pass)' : 'Postgraduate (Master\'s & PhD)'}</strong> profile saved.
              </p>
              <p>
                To switch to <strong>{pendingSwitchType === 'undergraduate' ? 'Graduation (Class 12th Pass)' : 'Postgraduate (Master\'s & PhD)'}</strong>, your previous <strong>{profileType === 'undergraduate' ? 'Graduation' : 'Postgraduate'}</strong> profile data will be deleted from the database to prevent cross-profile data collision.
              </p>
            </div>

            <div className="flex items-center justify-end gap-2.5 pt-2">
              <button
                type="button"
                onClick={() => { setShowSwitchModal(false); setPendingSwitchType(null); }}
                className="btn-secondary text-xs px-4 py-2.5 rounded-xl font-semibold"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={confirmDeleteAndSwitch}
                className="bg-red-600 hover:bg-red-700 text-white text-xs font-bold px-4 py-2.5 rounded-xl transition-all shadow-sm flex items-center gap-1.5"
              >
                <Trash2 className="w-4 h-4" />
                <span>Delete Previous & Proceed</span>
              </button>
            </div>
          </motion.div>
        </div>
      )}

      {/* Delete Confirmation Modal */}
      {showDeleteConfirm && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <motion.div
            initial={{ scale: 0.95, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            className="bg-white rounded-2xl p-6 max-w-md w-full space-y-4 shadow-xl border border-gray-100"
          >
            <div className="flex items-center gap-3 text-red-600">
              <div className="w-10 h-10 rounded-full bg-red-100 flex items-center justify-center shrink-0">
                <AlertTriangle className="w-5 h-5 text-red-600" />
              </div>
              <div>
                <h3 className="font-bold text-gray-900 text-lg">Delete Profile?</h3>
                <p className="text-xs text-gray-500">This action cannot be undone.</p>
              </div>
            </div>

            <p className="text-xs text-gray-600 leading-relaxed bg-red-50 p-3 rounded-xl border border-red-100">
              Deleting your profile will permanently remove your stored academic scores, budget preferences, and uploaded documents.
            </p>

            <div className="flex items-center justify-end gap-3 pt-2">
              <button
                type="button"
                onClick={() => setShowDeleteConfirm(false)}
                className="btn-secondary text-xs px-4 py-2"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={() => deleteMutation.mutate()}
                disabled={deleteMutation.isPending}
                className="bg-red-600 hover:bg-red-700 text-white text-xs font-bold px-4 py-2 rounded-xl transition-colors flex items-center gap-1.5 disabled:opacity-50"
              >
                {deleteMutation.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Trash2 className="w-3.5 h-3.5" />}
                Yes, Delete Profile
              </button>
            </div>
          </motion.div>
        </div>
      )}
    </div>
  )
}
