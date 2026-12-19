import React, { useEffect, useState } from 'react';
import {
  CreditCard,
  Printer,
  Plus,
  Receipt,
  X,
  Wallet,
  CheckCircle2,
} from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';
import {
  FeePaymentItem,
  FeeStructureItem,
  FeeSummary,
  StudentFeeInvoice,
  StudentFeeLedger,
  StudentPaginatedResponse,
  StudentRecord,
} from '../types';

export const FeesPage: React.FC = () => {
  const { user } = useAuth();
  const isAdmin = user?.role === 'ADMIN';

  const [summary, setSummary] = useState<FeeSummary | null>(null);
  const [students, setStudents] = useState<StudentRecord[]>([]);
  const [selectedStudentId, setSelectedStudentId] = useState<string>('');
  const [ledger, setLedger] = useState<StudentFeeLedger | null>(null);
  const [structures, setStructures] = useState<FeeStructureItem[]>([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Payment Modal State
  const [payingInvoice, setPayingInvoice] = useState<StudentFeeInvoice | null>(
    null
  );
  const [payAmount, setPayAmount] = useState('');
  const [payMethod, setPayMethod] = useState<
    'CASH' | 'ONLINE' | 'CARD' | 'BANK_TRANSFER'
  >('ONLINE');
  const [payRef, setPayRef] = useState('');
  const [payError, setPayError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  // Receipt Print Modal
  const [activeReceipt, setActiveReceipt] = useState<{
    payment: FeePaymentItem;
    invoiceName: string;
    studentName: string;
    enrollmentNumber: string;
  } | null>(null);

  const loadInitial = async () => {
    setLoading(true);
    setError(null);
    try {
      if (isAdmin) {
        const [sumRes, studRes, strRes] = await Promise.all([
          api.get<FeeSummary>('/fees/summary'),
          api.get<StudentPaginatedResponse>('/students/', {
            params: { limit: 100 },
          }),
          api.get<FeeStructureItem[]>('/fees/structures'),
        ]);
        setSummary(sumRes.data);
        setStudents(studRes.data.items);
        setStructures(strRes.data);
        if (studRes.data.items.length > 0 && !selectedStudentId) {
          setSelectedStudentId(String(studRes.data.items[0].id));
        }
      } else {
        setError(
          'Full institutional fee management is restricted to Administrators.'
        );
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load fee data.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (user) {
      loadInitial();
    }
  }, [user]);

  const loadStudentLedger = async (studentId: string) => {
    if (!studentId) return;
    try {
      const res = await api.get<StudentFeeLedger>(
        `/fees/student-dues/${studentId}`
      );
      setLedger(res.data);
    } catch {
      setLedger(null);
    }
  };

  useEffect(() => {
    if (selectedStudentId && isAdmin) {
      loadStudentLedger(selectedStudentId);
    }
  }, [selectedStudentId, isAdmin]);

  const openPayModal = (invoice: StudentFeeInvoice) => {
    setPayingInvoice(invoice);
    setPayAmount(String(invoice.balance_due));
    setPayMethod('ONLINE');
    setPayRef('');
    setPayError(null);
  };

  const handleRecordPayment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!payingInvoice) return;
    setPayError(null);
    setSubmitting(true);

    try {
      const res = await api.post<FeePaymentItem>('/fees/payments', {
        student_fee_id: payingInvoice.id,
        amount_paid: Number(payAmount),
        payment_method: payMethod,
        transaction_reference: payRef.trim() || null,
      });

      const savedInvoiceName = payingInvoice.fee_name;
      setPayingInvoice(null);

      // Refresh summary & ledger
      const [sumRes] = await Promise.all([
        api.get<FeeSummary>('/fees/summary'),
        loadStudentLedger(selectedStudentId),
      ]);
      setSummary(sumRes.data);

      if (ledger) {
        setActiveReceipt({
          payment: res.data,
          invoiceName: savedInvoiceName,
          studentName: ledger.student_name,
          enrollmentNumber: ledger.enrollment_number,
        });
      }
    } catch (err: any) {
      setPayError(err.response?.data?.detail || 'Payment failed.');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="p-8 text-center text-sm text-slate-400">
        Loading fee management ledger...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">
          Fee Management & Receipts
        </h1>
        <p className="text-sm text-slate-500">
          Track student fee balances, record payments, and print official receipts.
        </p>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 text-amber-800 text-sm">
          {error}
        </div>
      )}

      {/* Institution Fee Summary */}
      {summary && (
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-5">
          <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-500">
              <span>Total Billed</span>
              <Wallet className="w-4 h-4 text-indigo-600" />
            </div>
            <div className="text-2xl font-bold text-slate-900 mt-2">
              ${summary.total_billed.toLocaleString()}
            </div>
            <p className="text-xs text-slate-500 mt-1">
              {structures.length} active fee structure(s)
            </p>
          </div>

          <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-500">
              <span>Collected Revenue</span>
              <CheckCircle2 className="w-4 h-4 text-emerald-600" />
            </div>
            <div className="text-2xl font-bold text-emerald-600 mt-2">
              ${summary.total_collected.toLocaleString()}
            </div>
            <p className="text-xs text-slate-500 mt-1">
              {summary.paid_invoices} invoice(s) fully settled
            </p>
          </div>

          <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-500">
              <span>Pending Dues</span>
              <CreditCard className="w-4 h-4 text-amber-600" />
            </div>
            <div className="text-2xl font-bold text-amber-600 mt-2">
              ${summary.total_pending.toLocaleString()}
            </div>
            <p className="text-xs text-slate-500 mt-1">
              {summary.pending_invoices} open invoice(s)
            </p>
          </div>
        </div>
      )}

      {/* Student Selector */}
      {isAdmin && (
        <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex-1 max-w-md">
            <label className="block text-xs font-semibold text-slate-500 mb-1">
              Select Student Account
            </label>
            <select
              value={selectedStudentId}
              onChange={(e) => setSelectedStudentId(e.target.value)}
              className="w-full px-3.5 py-2 rounded-xl border border-slate-200 text-sm bg-white"
            >
              {students.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.enrollment_number} — {s.user.first_name} {s.user.last_name}
                </option>
              ))}
            </select>
          </div>

          {ledger && (
            <div className="flex items-center gap-6 text-sm">
              <div>
                <div className="text-xs text-slate-500">Total Paid</div>
                <div className="font-bold text-emerald-600">
                  ${ledger.total_paid.toLocaleString()}
                </div>
              </div>
              <div>
                <div className="text-xs text-slate-500">Balance Due</div>
                <div className="font-bold text-rose-600">
                  ${ledger.total_outstanding.toLocaleString()}
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Student Fee Ledger Table */}
      {ledger && (
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="px-6 py-3.5">Fee Category</th>
                  <th className="px-6 py-3.5">Due Date</th>
                  <th className="px-6 py-3.5">Net Payable</th>
                  <th className="px-6 py-3.5">Paid</th>
                  <th className="px-6 py-3.5">Balance</th>
                  <th className="px-6 py-3.5">Status</th>
                  <th className="px-6 py-3.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {ledger.items.length === 0 ? (
                  <tr>
                    <td
                      colSpan={7}
                      className="px-6 py-8 text-center text-slate-500"
                    >
                      No fee invoices assigned to this student yet.
                    </td>
                  </tr>
                ) : (
                  ledger.items.map((inv) => (
                    <tr key={inv.id} className="hover:bg-slate-50/80">
                      <td className="px-6 py-4 font-semibold text-slate-900">
                        {inv.fee_name}
                      </td>
                      <td className="px-6 py-4 text-slate-600">
                        {inv.due_date}
                      </td>
                      <td className="px-6 py-4 font-medium">
                        ${inv.net_amount.toLocaleString()}
                      </td>
                      <td className="px-6 py-4 text-emerald-600 font-medium">
                        ${inv.amount_paid.toLocaleString()}
                      </td>
                      <td className="px-6 py-4 text-rose-600 font-semibold">
                        ${inv.balance_due.toLocaleString()}
                      </td>
                      <td className="px-6 py-4">
                        <span
                          className={`px-2.5 py-1 rounded-full text-xs font-bold ${
                            inv.status === 'PAID'
                              ? 'bg-emerald-50 text-emerald-700'
                              : inv.status === 'PARTIAL'
                              ? 'bg-amber-50 text-amber-700'
                              : 'bg-rose-50 text-rose-700'
                          }`}
                        >
                          {inv.status}
                        </span>
                      </td>
                      <td className="px-6 py-4 text-right space-x-2">
                        {inv.balance_due > 0 && (
                          <button
                            type="button"
                            onClick={() => openPayModal(inv)}
                            className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold cursor-pointer"
                          >
                            <Plus className="w-3.5 h-3.5" />
                            Collect Fee
                          </button>
                        )}
                        {inv.payments.length > 0 && (
                          <button
                            type="button"
                            onClick={() =>
                              setActiveReceipt({
                                payment: inv.payments[inv.payments.length - 1],
                                invoiceName: inv.fee_name,
                                studentName: ledger.student_name,
                                enrollmentNumber: ledger.enrollment_number,
                              })
                            }
                            className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-200 hover:bg-slate-100 text-slate-700 text-xs font-semibold cursor-pointer"
                          >
                            <Receipt className="w-3.5 h-3.5" />
                            Receipt
                          </button>
                        )}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Payment Modal */}
      {payingInvoice && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full shadow-2xl border border-slate-200">
            <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
              <h3 className="text-lg font-bold text-slate-900">
                Record Fee Payment
              </h3>
              <button
                onClick={() => setPayingInvoice(null)}
                className="text-slate-400 hover:text-slate-600"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form
              onSubmit={handleRecordPayment}
              className="p-6 space-y-4 text-sm"
            >
              {payError && (
                <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs">
                  {payError}
                </div>
              )}

              <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
                <div className="text-xs text-slate-500">Invoice</div>
                <div className="font-bold text-slate-900">
                  {payingInvoice.fee_name}
                </div>
                <div className="text-xs text-rose-600 font-semibold mt-1">
                  Remaining Balance: ${payingInvoice.balance_due}
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">
                  Payment Amount ($)
                </label>
                <input
                  type="number"
                  step="0.01"
                  min="0.01"
                  max={payingInvoice.balance_due}
                  required
                  value={payAmount}
                  onChange={(e) => setPayAmount(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-slate-300"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">
                  Payment Method
                </label>
                <select
                  value={payMethod}
                  onChange={(e) =>
                    setPayMethod(
                      e.target.value as
                        | 'CASH'
                        | 'ONLINE'
                        | 'CARD'
                        | 'BANK_TRANSFER'
                    )
                  }
                  className="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white"
                >
                  <option value="ONLINE">Online / UPI</option>
                  <option value="CARD">Card</option>
                  <option value="BANK_TRANSFER">Bank Transfer</option>
                  <option value="CASH">Cash</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">
                  Transaction Reference (Optional)
                </label>
                <input
                  type="text"
                  placeholder="e.g., TXN-88412"
                  value={payRef}
                  onChange={(e) => setPayRef(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-slate-300"
                />
              </div>

              <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => setPayingInvoice(null)}
                  className="px-4 py-2 rounded-xl border border-slate-200 text-slate-600"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-semibold"
                >
                  {submitting ? 'Processing...' : 'Confirm Payment'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Printable Official Receipt Modal */}
      {activeReceipt && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full shadow-2xl border border-slate-200 overflow-hidden">
            <div className="bg-indigo-600 px-6 py-5 text-white flex items-center justify-between">
              <div>
                <h3 className="text-lg font-bold">NEXORA ERP</h3>
                <p className="text-xs text-indigo-100">
                  Official Fee Payment Receipt
                </p>
              </div>
              <button
                onClick={() => setActiveReceipt(null)}
                className="text-indigo-200 hover:text-white"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="p-6 space-y-4 text-sm">
              <div className="flex justify-between items-center pb-3 border-b border-dashed border-slate-300">
                <span className="text-xs text-slate-500 uppercase font-semibold">
                  Receipt #
                </span>
                <span className="font-mono font-bold text-indigo-600">
                  {activeReceipt.payment.receipt_number}
                </span>
              </div>

              <div className="space-y-2 text-xs">
                <div className="flex justify-between">
                  <span className="text-slate-500">Student Name:</span>
                  <span className="font-semibold text-slate-900">
                    {activeReceipt.studentName}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Enrollment #:</span>
                  <span className="font-mono font-semibold text-slate-900">
                    {activeReceipt.enrollmentNumber}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Fee Category:</span>
                  <span className="font-semibold text-slate-900">
                    {activeReceipt.invoiceName}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Payment Method:</span>
                  <span className="font-semibold text-slate-900">
                    {activeReceipt.payment.payment_method}
                  </span>
                </div>
                {activeReceipt.payment.transaction_reference && (
                  <div className="flex justify-between">
                    <span className="text-slate-500">Reference:</span>
                    <span className="font-mono text-slate-800">
                      {activeReceipt.payment.transaction_reference}
                    </span>
                  </div>
                )}
              </div>

              <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200 flex items-center justify-between">
                <span className="text-xs font-semibold text-emerald-800 uppercase">
                  Amount Paid
                </span>
                <span className="text-xl font-bold text-emerald-700">
                  ${Number(activeReceipt.payment.amount_paid).toLocaleString()}
                </span>
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => window.print()}
                  className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold cursor-pointer"
                >
                  <Printer className="w-4 h-4" />
                  Print Receipt
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
