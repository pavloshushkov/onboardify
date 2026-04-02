export type UserStatus = 'REGISTERED' | 'PENDING_APPROVAL' | 'ACTIVE' | 'REJECTED'

export type OnboardingSessionStatus = 'IN_PROGRESS' | 'COMPLETED' | 'EXPIRED'

export interface SessionQuestion {
  id: number
  question_text: string
  type: 'YES_NO' | 'FILE'
  is_required: boolean
  order: number
  answer_boolean: boolean | null
  has_file: boolean
  /** Stored PDF filename from backend, if present. */
  file_name?: string | null
}

export interface OnboardingSession {
  id: number
  version_label: string
  status: OnboardingSessionStatus
  started_at: string
  completed_at: string | null
  expires_at: string
  is_current: boolean
  /** Per-session PDF limit from API. */
  max_pdf_files_per_session?: number
  questions: SessionQuestion[]
}

export interface MeUser {
  id: number
  email: string
  first_name: string
  last_name: string
  date_of_birth: string
  status: UserStatus
  is_active: boolean
}
