import { Check, ChevronDown, Eye, EyeOff, KeyRound, ShieldCheck, UserPlus } from 'lucide-react'
import { useEffect, useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { authApi } from '../api/auth'
import { NephroPulseLogo } from '../components/brand/NephroPulseLogo'
import { Button } from '../components/ui/Button'
import { cn } from '../components/ui/cn'
import { LAST_LOGIN_ID_KEY, useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'

type ViewMode = 'login' | 'signup' | 'verify-otp' | 'forgot' | 'reset-otp'

const SPECIAL_RE = /[!@#$%^&*(),.?":{}|<>]/

function checkPasswordRules(password: string) {
  return [
    { label: '8+ chars', ok: password.length >= 8 },
    { label: '1 uppercase', ok: /[A-Z]/.test(password) },
    { label: '1 number', ok: /[0-9]/.test(password) },
    { label: '1 symbol', ok: SPECIAL_RE.test(password) },
  ]
}

function PasswordInput({
  id,
  label,
  value,
  onChange,
  placeholder,
  show,
  onToggle,
  compact = false,
}: {
  id: string
  label: string
  value: string
  onChange: (value: string) => void
  placeholder?: string
  show: boolean
  onToggle: () => void
  compact?: boolean
}) {
  return (
    <div>
      <label htmlFor={id} className="block text-[12px] font-semibold text-navy-ink">
        {label}
      </label>
      <div className="relative mt-1">
        <input
          id={id}
          type={show ? 'text' : 'password'}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={placeholder}
          required
          className={cn(
            'w-full rounded-control pl-3 pr-10 text-[14px]',
            compact ? 'h-9' : 'h-10',
          )}
        />
        <button
          type="button"
          onClick={onToggle}
          aria-label={show ? 'Hide password' : 'Show password'}
          className="absolute right-2 top-1/2 -translate-y-1/2 rounded-control p-1 text-slate transition-colors hover:bg-chip-bg hover:text-navy-ink"
        >
          {show ? <EyeOff className="h-4 w-4" aria-hidden /> : <Eye className="h-4 w-4" aria-hidden />}
        </button>
      </div>
    </div>
  )
}

function PasswordChecklist({ password }: { password: string }) {
  const rules = checkPasswordRules(password)
  return (
    <ul className="grid grid-cols-2 gap-x-3 gap-y-1 rounded-control border border-well-line bg-well px-3 py-2 text-[12px] sm:grid-cols-4">
      {rules.map((r) => (
        <li
          key={r.label}
          className={cn('flex items-center gap-1 font-normal', r.ok ? 'text-teal-text font-semibold' : 'text-slate')}
        >
          <Check className={cn('h-3 w-3 shrink-0', r.ok ? 'text-teal' : 'text-slate/60')} aria-hidden />
          {r.label}
        </li>
      ))}
    </ul>
  )
}

export function AuthPortal() {
  const navigate = useNavigate()
  const { setSession } = useAuth()
  const { push } = useToast()

  const [mode, setMode] = useState<ViewMode>('login')
  const [showDemo, setShowDemo] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [demoOtp, setDemoOtp] = useState<string | null>(null)
  const [resendTimer, setResendTimer] = useState(0)

  // Login fields (permanently remember last login ID)
  const [loginIdent, setLoginIdent] = useState(() => {
    try {
      return window.localStorage.getItem(LAST_LOGIN_ID_KEY) ?? ''
    } catch {
      return ''
    }
  })
  const [loginPassword, setLoginPassword] = useState('')
  const [showLoginPw, setShowLoginPw] = useState(false)

  // Signup fields
  const [fullName, setFullName] = useState('')
  const [role, setRole] = useState<'Nurse' | 'Doctor'>('Nurse')
  const [clinicianId, setClinicianId] = useState('')
  const [email, setEmail] = useState('')
  const [mobile, setMobile] = useState('')
  const [signupPw, setSignupPw] = useState('')
  const [confirmPw, setConfirmPw] = useState('')
  const [showSignupPw, setShowSignupPw] = useState(false)
  const [showConfirmPw, setShowConfirmPw] = useState(false)
  const [otpCode, setOtpCode] = useState('')

  // Forgot / Reset fields
  const [resetCid, setResetCid] = useState('')
  const [resetMobile, setResetMobile] = useState('')
  const [resetEmail, setResetEmail] = useState('')
  const [resetOtp, setResetOtp] = useState('')
  const [newPw, setNewPw] = useState('')
  const [confirmNewPw, setConfirmNewPw] = useState('')
  const [showNewPw, setShowNewPw] = useState(false)
  const [showConfirmNewPw, setShowConfirmNewPw] = useState(false)

  useEffect(() => {
    if (resendTimer <= 0) return
    const timer = window.setTimeout(() => setResendTimer((t) => Math.max(0, t - 1)), 1000)
    return () => window.clearTimeout(timer)
  }, [resendTimer])

  const resetMessages = () => {
    setError('')
    setNotice('')
  }

  const handleLogin = async (e: FormEvent) => {
    e.preventDefault()
    resetMessages()
    setBusy(true)
    try {
      const res = await authApi.login(loginIdent.trim(), loginPassword)
      try {
        window.localStorage.setItem(LAST_LOGIN_ID_KEY, loginIdent.trim())
      } catch {
        // ignore storage errors
      }
      setSession(res)
      push(`Signed in as ${res.clinician.full_name} (${res.clinician.role})`, 'success')
      navigate('/')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Sign in failed.')
    } finally {
      setBusy(false)
    }
  }

  const handleSignup = async (e: FormEvent) => {
    e.preventDefault()
    resetMessages()
    const failedRule = checkPasswordRules(signupPw).find((r) => !r.ok)
    if (failedRule) {
      setError(`Password requirement missing: ${failedRule.label}.`)
      return
    }
    if (signupPw !== confirmPw) {
      setError('Password and Confirm Password do not match.')
      return
    }
    const digits = mobile.replace(/\D/g, '')
    if (digits.length !== 10) {
      setError('Enter a valid 10-digit mobile number.')
      return
    }
    setBusy(true)
    try {
      const res = await authApi.register({
        full_name: fullName.trim(),
        role,
        clinician_id: clinicianId.trim().toUpperCase(),
        email: email.trim().toLowerCase(),
        mobile_number: digits,
        password: signupPw,
      })
      setDemoOtp(res.demo_otp_preview)
      setNotice(res.message)
      setResendTimer(30)
      setOtpCode('')
      setMode('verify-otp')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Registration failed.')
    } finally {
      setBusy(false)
    }
  }

  const handleVerifyOtp = async (e: FormEvent) => {
    e.preventDefault()
    resetMessages()
    setBusy(true)
    try {
      const res = await authApi.verifyOtp(email.trim().toLowerCase(), otpCode.trim())
      setSession(res)
      push(`Account activated — welcome, ${res.clinician.full_name}.`, 'success')
      navigate('/')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Invalid verification code.')
    } finally {
      setBusy(false)
    }
  }

  const handleResend = async (purpose: 'signup' | 'reset') => {
    resetMessages()
    const targetEmail = purpose === 'signup' ? email.trim().toLowerCase() : resetEmail
    setBusy(true)
    try {
      const res = await authApi.resendOtp(targetEmail, purpose)
      setDemoOtp(res.demo_otp_preview)
      setNotice(res.message)
      setResendTimer(30)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not resend code.')
    } finally {
      setBusy(false)
    }
  }

  const handleForgot = async (e: FormEvent) => {
    e.preventDefault()
    resetMessages()
    setBusy(true)
    try {
      const res = await authApi.forgotPassword(resetCid.trim().toUpperCase(), resetMobile.replace(/\D/g, ''))
      setResetEmail(res.email)
      setDemoOtp(res.demo_otp_preview)
      setNotice(res.message)
      setResendTimer(30)
      setMode('reset-otp')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Account verification failed.')
    } finally {
      setBusy(false)
    }
  }

  const handleResetPassword = async (e: FormEvent) => {
    e.preventDefault()
    resetMessages()
    const failedRule = checkPasswordRules(newPw).find((r) => !r.ok)
    if (failedRule) {
      setError(`Password requirement missing: ${failedRule.label}.`)
      return
    }
    if (newPw !== confirmNewPw) {
      setError('New Password and Confirm Password do not match.')
      return
    }
    setBusy(true)
    try {
      const res = await authApi.resetPassword(resetCid.trim().toUpperCase(), resetOtp.trim(), newPw)
      push(res.message, 'success')
      setMode('login')
      setLoginIdent(resetCid.trim().toUpperCase())
      setLoginPassword('')
      setDemoOtp(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Password reset failed.')
    } finally {
      setBusy(false)
    }
  }

  const fillDemo = (ident: string, pw: string) => {
    setLoginIdent(ident)
    setLoginPassword(pw)
    setMode('login')
    resetMessages()
  }

  const isSignup = mode === 'signup'

  return (
    <div className="flex min-h-screen flex-col items-center justify-center px-4 py-4">
      <div className={cn('flex flex-col items-center text-center', isSignup ? 'mb-3' : 'mb-5')}>
        <NephroPulseLogo size={isSignup ? 'md' : 'lg'} showSubtitle={!isSignup} />
      </div>

      <div
        className={cn(
          'w-full rounded-card border border-line bg-card shadow-card',
          isSignup ? 'max-w-[600px] p-5' : 'max-w-md p-6',
        )}
      >
        {mode === 'login' ? (
          <form onSubmit={(e) => void handleLogin(e)} className="space-y-4">
            <div>
              <h1 className="font-display text-[20px] font-semibold text-navy-ink">Clinician sign in</h1>
              <p className="mt-0.5 text-[12px] text-slate">Sign in to review patient risks and care actions.</p>
            </div>

            {error ? (
              <p className="rounded-control border border-crimson-border bg-crimson-tint px-3 py-2 text-[12px] font-semibold text-crimson">
                {error}
              </p>
            ) : null}

            <div>
              <label htmlFor="login-ident" className="block text-[12px] font-semibold text-navy-ink">
                Clinician ID or email
              </label>
              <input
                id="login-ident"
                value={loginIdent}
                onChange={(e) => setLoginIdent(e.target.value)}
                placeholder="e.g. RN-104 or dr.arjun@hospital.org"
                required
                className="mt-1 h-10 w-full rounded-control px-3 text-[14px]"
              />
            </div>

            <PasswordInput
              id="login-pw"
              label="Password"
              value={loginPassword}
              onChange={setLoginPassword}
              placeholder="Enter password"
              show={showLoginPw}
              onToggle={() => setShowLoginPw((v) => !v)}
            />

            <div className="flex items-center justify-between text-[12px]">
              <button
                type="button"
                onClick={() => {
                  resetMessages()
                  setMode('forgot')
                }}
                className="font-normal text-slate hover:text-navy-brand hover:underline"
              >
                Forgot password?
              </button>
              <button
                type="button"
                onClick={() => {
                  resetMessages()
                  setMode('signup')
                }}
                className="font-semibold text-teal-text hover:underline"
              >
                Create clinician account
              </button>
            </div>

            <Button type="submit" loading={busy} className="h-10 w-full">
              Sign in
            </Button>

            <div className="border-t border-well-line pt-3">
              <button
                type="button"
                onClick={() => setShowDemo((v) => !v)}
                className="flex w-full items-center justify-between text-[12px] font-normal text-slate hover:text-navy-ink"
              >
                <span>Demo credentials</span>
                <ChevronDown className={cn('h-4 w-4 transition-transform', showDemo ? 'rotate-180' : '')} aria-hidden />
              </button>
              {showDemo ? (
                <div className="mt-2 grid grid-cols-1 gap-2 rounded-control border border-well-line bg-well p-2.5 text-[12px]">
                  <button
                    type="button"
                    onClick={() => fillDemo('RN-104', 'Nurse@1040')}
                    className="flex items-center justify-between rounded-control border border-line bg-card px-3 py-2 text-left hover:border-teal"
                  >
                    <div>
                      <p className="font-semibold text-navy-ink">RN Priya Sharma · Nurse</p>
                      <p className="font-mono text-slate">RN-104 · Nurse@1040</p>
                    </div>
                    <span className="font-semibold text-teal-text">Use</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => fillDemo('DR-208', 'Doctor@2080')}
                    className="flex items-center justify-between rounded-control border border-line bg-card px-3 py-2 text-left hover:border-teal"
                  >
                    <div>
                      <p className="font-semibold text-navy-ink">Dr. Arjun Mehta · Doctor</p>
                      <p className="font-mono text-slate">DR-208 · Doctor@2080</p>
                    </div>
                    <span className="font-semibold text-teal-text">Use</span>
                  </button>
                </div>
              ) : null}
            </div>
          </form>
        ) : null}

        {mode === 'signup' ? (
          <form onSubmit={(e) => void handleSignup(e)} className="space-y-3">
            <div className="flex items-center justify-between border-b border-well-line pb-2">
              <div className="flex items-center gap-2">
                <UserPlus className="h-4 w-4 text-navy-brand" aria-hidden />
                <h1 className="font-display text-[20px] font-semibold text-navy-ink">Create clinician account</h1>
              </div>
              <button
                type="button"
                onClick={() => {
                  resetMessages()
                  setMode('login')
                }}
                className="text-[12px] font-semibold text-teal-text hover:underline"
              >
                Sign in instead
              </button>
            </div>

            {error ? (
              <p className="rounded-control border border-crimson-border bg-crimson-tint px-3 py-1.5 text-[12px] font-semibold text-crimson">
                {error}
              </p>
            ) : null}

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div className="sm:col-span-2">
                <label htmlFor="su-name" className="block text-[12px] font-semibold text-navy-ink">
                  Full name
                </label>
                <input
                  id="su-name"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="e.g. Priya Sharma"
                  required
                  className="mt-1 h-9 w-full rounded-control px-3 text-[14px]"
                />
              </div>

              <div>
                <label htmlFor="su-role" className="block text-[12px] font-semibold text-navy-ink">
                  Role
                </label>
                <select
                  id="su-role"
                  value={role}
                  onChange={(e) => setRole(e.target.value as 'Nurse' | 'Doctor')}
                  className="mt-1 h-9 w-full rounded-control px-3 text-[14px]"
                >
                  <option value="Nurse">Nurse</option>
                  <option value="Doctor">Doctor</option>
                </select>
              </div>

              <div>
                <label htmlFor="su-cid" className="block text-[12px] font-semibold text-navy-ink">
                  Clinician ID
                </label>
                <input
                  id="su-cid"
                  value={clinicianId}
                  onChange={(e) => setClinicianId(e.target.value)}
                  placeholder={role === 'Doctor' ? 'DR-305' : 'RN-201'}
                  required
                  className="mt-1 h-9 w-full rounded-control px-3 font-mono text-[14px]"
                />
              </div>

              <div>
                <label htmlFor="su-email" className="block text-[12px] font-semibold text-navy-ink">
                  Email address
                </label>
                <input
                  id="su-email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="clinician@hospital.org"
                  required
                  className="mt-1 h-9 w-full rounded-control px-3 text-[14px]"
                />
              </div>

              <div>
                <label htmlFor="su-mobile" className="block text-[12px] font-semibold text-navy-ink">
                  Mobile number (10 digits)
                </label>
                <input
                  id="su-mobile"
                  inputMode="numeric"
                  value={mobile}
                  onChange={(e) => setMobile(e.target.value)}
                  placeholder="9876543210"
                  required
                  className="mt-1 h-9 w-full rounded-control px-3 font-mono text-[14px]"
                />
              </div>

              <PasswordInput
                id="su-pw"
                label="Password"
                value={signupPw}
                onChange={setSignupPw}
                placeholder="Create password"
                show={showSignupPw}
                onToggle={() => setShowSignupPw((v) => !v)}
                compact
              />

              <PasswordInput
                id="su-cpw"
                label="Confirm password"
                value={confirmPw}
                onChange={setConfirmPw}
                placeholder="Re-enter password"
                show={showConfirmPw}
                onToggle={() => setShowConfirmPw((v) => !v)}
                compact
              />
            </div>

            <PasswordChecklist password={signupPw} />

            <Button type="submit" loading={busy} className="h-10 w-full">
              Send verification code
            </Button>
          </form>
        ) : null}

        {mode === 'verify-otp' ? (
          <form onSubmit={(e) => void handleVerifyOtp(e)} className="space-y-4">
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-navy-brand" aria-hidden />
              <h1 className="font-display text-[20px] font-semibold text-navy-ink">Verify email OTP</h1>
            </div>
            <p className="text-[12px] text-slate">
              Enter the 6-digit verification code sent to <strong className="text-navy-ink">{email}</strong>.
            </p>
            {demoOtp ? (
              <div className="rounded-control border border-amber-border bg-amber-tint px-3 py-2 text-[12px] text-amber">
                <strong>Local demo mode</strong> — Your OTP is{' '}
                <span className="font-mono text-[14px] font-semibold text-navy-ink">{demoOtp}</span>
              </div>
            ) : null}
            {notice ? <p className="text-[12px] font-semibold text-navy-brand">{notice}</p> : null}
            {error ? (
              <p className="rounded-control border border-crimson-border bg-crimson-tint px-3 py-2 text-[12px] font-semibold text-crimson">
                {error}
              </p>
            ) : null}
            <input
              value={otpCode}
              onChange={(e) => setOtpCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
              placeholder="000000"
              aria-label="6-digit OTP code"
              required
              className="h-11 w-full rounded-control px-4 text-center font-mono text-[20px] tracking-[0.4em]"
            />
            <Button type="submit" loading={busy} className="h-10 w-full">
              Verify &amp; activate account
            </Button>
            <div className="flex items-center justify-between text-[12px]">
              <button
                type="button"
                disabled={resendTimer > 0 || busy}
                onClick={() => void handleResend('signup')}
                className="font-semibold text-teal-text hover:underline disabled:opacity-50"
              >
                {resendTimer > 0 ? `Resend OTP in ${resendTimer}s` : 'Resend OTP'}
              </button>
              <button
                type="button"
                onClick={() => {
                  resetMessages()
                  setMode('login')
                }}
                className="text-slate hover:text-navy-ink"
              >
                Back to sign in
              </button>
            </div>
          </form>
        ) : null}

        {mode === 'forgot' ? (
          <form onSubmit={(e) => void handleForgot(e)} className="space-y-4">
            <div className="flex items-center gap-2">
              <KeyRound className="h-4 w-4 text-navy-brand" aria-hidden />
              <h1 className="font-display text-[20px] font-semibold text-navy-ink">Forgot password</h1>
            </div>
            <p className="text-[12px] text-slate">Enter your Clinician ID and registered mobile number to receive a reset code.</p>
            {error ? (
              <p className="rounded-control border border-crimson-border bg-crimson-tint px-3 py-2 text-[12px] font-semibold text-crimson">
                {error}
              </p>
            ) : null}
            <div>
              <label htmlFor="fp-cid" className="block text-[12px] font-semibold text-navy-ink">
                Clinician ID
              </label>
              <input
                id="fp-cid"
                value={resetCid}
                onChange={(e) => setResetCid(e.target.value)}
                placeholder="e.g. RN-104"
                required
                className="mt-1 h-10 w-full rounded-control px-3 font-mono text-[14px]"
              />
            </div>
            <div>
              <label htmlFor="fp-mobile" className="block text-[12px] font-semibold text-navy-ink">
                Registered mobile number
              </label>
              <input
                id="fp-mobile"
                inputMode="numeric"
                value={resetMobile}
                onChange={(e) => setResetMobile(e.target.value)}
                placeholder="9876543210"
                required
                className="mt-1 h-10 w-full rounded-control px-3 font-mono text-[14px]"
              />
            </div>
            <Button type="submit" loading={busy} className="h-10 w-full">
              Send reset OTP
            </Button>
            <button
              type="button"
              onClick={() => {
                resetMessages()
                setMode('login')
              }}
              className="w-full text-center text-[12px] font-semibold text-teal-text hover:underline"
            >
              Back to sign in
            </button>
          </form>
        ) : null}

        {mode === 'reset-otp' ? (
          <form onSubmit={(e) => void handleResetPassword(e)} className="space-y-3">
            <h1 className="font-display text-[20px] font-semibold text-navy-ink">Set new password</h1>
            {demoOtp ? (
              <div className="rounded-control border border-amber-border bg-amber-tint px-3 py-2 text-[12px] text-amber">
                <strong>Local demo mode</strong> — Your Reset OTP is{' '}
                <span className="font-mono text-[14px] font-semibold text-navy-ink">{demoOtp}</span>
              </div>
            ) : null}
            {notice ? <p className="text-[12px] text-navy-brand">{notice}</p> : null}
            {error ? (
              <p className="rounded-control border border-crimson-border bg-crimson-tint px-3 py-2 text-[12px] font-semibold text-crimson">
                {error}
              </p>
            ) : null}
            <input
              value={resetOtp}
              onChange={(e) => setResetOtp(e.target.value.replace(/\D/g, '').slice(0, 6))}
              placeholder="6-digit Reset OTP"
              required
              className="h-10 w-full rounded-control px-3 text-center font-mono text-[16px] tracking-[0.35em]"
            />
            <PasswordInput
              id="rp-pw"
              label="New password"
              value={newPw}
              onChange={setNewPw}
              show={showNewPw}
              onToggle={() => setShowNewPw((v) => !v)}
              compact
            />
            <PasswordChecklist password={newPw} />
            <PasswordInput
              id="rp-cpw"
              label="Confirm new password"
              value={confirmNewPw}
              onChange={setConfirmNewPw}
              show={showConfirmNewPw}
              onToggle={() => setShowConfirmNewPw((v) => !v)}
              compact
            />
            <Button type="submit" loading={busy} className="h-10 w-full">
              Update password
            </Button>
          </form>
        ) : null}
      </div>
    </div>
  )
}
