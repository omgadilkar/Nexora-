export interface UserProfile {
  id: number;
  role_id: number;
  email: string;
  first_name: string;
  last_name: string;
  phone_number?: string | null;
  is_active: boolean;
  role?: string;
}

export interface DashboardMetrics {
  total_students: number;
  total_staff: number;
  active_classes: number;
  attendance_rate: number;
  at_risk_students_count: number;
  total_fees_collected: number;
  total_fees_pending: number;
}

export interface AtRiskStudent {
  student_id: number;
  enrollment_number: string;
  student_name: string;
  section_id: number;
  total_sessions: number;
  attendance_percentage: number;
}

export interface UserSummary {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  phone_number?: string | null;
  is_active: boolean;
}

export interface StudentRecord {
  id: number;
  user_id: number;
  section_id: number;
  enrollment_number: string;
  date_of_birth: string;
  gender: 'MALE' | 'FEMALE' | 'OTHER';
  guardian_name: string;
  guardian_phone: string;
  address?: string | null;
  user: UserSummary;
}

export interface StudentPaginatedResponse {
  total: number;
  skip: number;
  limit: number;
  items: StudentRecord[];
}

export interface StaffRecord {
  id: number;
  user_id: number;
  employee_code: string;
  department: string;
  qualification: string;
  date_of_joining: string;
  user: UserSummary;
}

export interface StaffPaginatedResponse {
  total: number;
  skip: number;
  limit: number;
  items: StaffRecord[];
}

export interface AcademicYear {
  id: number;
  name: string;
  start_date: string;
  end_date: string;
  is_current: boolean;
}

export interface SchoolClass {
  id: number;
  academic_year_id: number;
  name: string;
  numerical_level: number;
}

export interface Section {
  id: number;
  class_id: number;
  name: string;
  room_number?: string | null;
}

export interface Subject {
  id: number;
  class_id: number;
  name: string;
  code: string;
}

export type AttendanceStatusType = 'PRESENT' | 'ABSENT' | 'LATE' | 'EXCUSED';

export interface AttendanceRecordItem {
  id: number;
  session_id: number;
  student_id: number;
  status: AttendanceStatusType;
  remarks?: string | null;
}

export interface AttendanceSessionItem {
  id: number;
  section_id: number;
  recorded_by_id: number;
  date: string;
  period_number: number;
  created_at: string;
  records: AttendanceRecordItem[];
}

export interface FeeStructureItem {
  id: number;
  academic_year_id: number;
  class_id: number;
  name: string;
  amount: string;
  due_date: string;
}

export interface FeePaymentItem {
  id: number;
  student_fee_id: number;
  receipt_number: string;
  amount_paid: string;
  payment_method: 'CASH' | 'BANK_TRANSFER' | 'ONLINE' | 'CARD';
  transaction_reference?: string | null;
  payment_date: string;
}

export interface StudentFeeInvoice {
  id: number;
  student_id: number;
  fee_structure_id: number;
  fee_name: string;
  due_date: string;
  gross_amount: number;
  discount_amount: number;
  net_amount: number;
  amount_paid: number;
  balance_due: number;
  status: 'PENDING' | 'PARTIAL' | 'PAID' | 'OVERDUE';
  payments: FeePaymentItem[];
}

export interface StudentFeeLedger {
  student_id: number;
  enrollment_number: string;
  student_name: string;
  total_billed: number;
  total_paid: number;
  total_outstanding: number;
  items: StudentFeeInvoice[];
}

export interface FeeSummary {
  total_billed: number;
  total_collected: number;
  total_pending: number;
  paid_invoices: number;
  pending_invoices: number;
}
