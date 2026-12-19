import React, { useEffect, useState } from 'react';
import {
  CheckCircle2,
  AlertTriangle,
  Calendar,
  Save,
  CheckCheck,
} from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';
import {
  AtRiskStudent,
  AttendanceSessionItem,
  AttendanceStatusType,
  Section,
  StaffPaginatedResponse,
  StaffRecord,
  StudentPaginatedResponse,
  StudentRecord,
} from '../types';

export const AttendancePage: React.FC = () => {
  const { user } = useAuth();
  const isPrivileged = user?.role === 'ADMIN' || user?.role === 'TEACHER';

  const [sections, setSections] = useState<Section[]>([]);
  const [selectedSection, setSelectedSection] = useState<string>('');
  const [dateStr, setDateStr] = useState<string>(
    new Date().toISOString().split('T')[0]
  );
  const [period, setPeriod] = useState<number>(1);
  const [staffList, setStaffList] = useState<StaffRecord[]>([]);
  const [selectedStaffId, setSelectedStaffId] = useState<string>('');

  const [students, setStudents] = useState<StudentRecord[]>([]);
  const [statuses, setStatuses] = useState<Record<number, AttendanceStatusType>>(
    {}
  );
  const [remarks, setRemarks] = useState<Record<number, string>>({});
  const [sessions, setSessions] = useState<AttendanceSessionItem[]>([]);
  const [atRisk, setAtRisk] = useState<AtRiskStudent[]>([]);

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState<{
    type: 'success' | 'error';
    text: string;
  } | null>(null);

  useEffect(() => {
    const loadInitial = async () => {
      try {
        const [secRes, staffRes, riskRes] = await Promise.all([
          api.get<Section[]>('/academics/sections'),
          isPrivileged
            ? api.get<StaffPaginatedResponse>('/staff/', { params: { limit: 50 } })
            : Promise.resolve(null),
          isPrivileged
            ? api.get<AtRiskStudent[]>('/attendance/at-risk')
            : Promise.resolve(null),
        ]);

        setSections(secRes.data);
        if (secRes.data.length > 0) {
          setSelectedSection(String(secRes.data[0].id));
        }

        if (staffRes) {
          setStaffList(staffRes.data.items);
          const ownStaff = staffRes.data.items.find(
            (s) => s.user_id === user?.id
          );
          if (ownStaff) {
            setSelectedStaffId(String(ownStaff.id));
          } else if (staffRes.data.items.length > 0) {
            setSelectedStaffId(String(staffRes.data.items[0].id));
          }
        }

        if (riskRes) {
          setAtRisk(riskRes.data);
        }
      } finally {
        setLoading(false);
      }
    };

    if (user) {
      loadInitial();
    }
  }, [user, isPrivileged]);

  const loadRosterAndSessions = async () => {
    if (!selectedSection || !isPrivileged) return;
    setFeedback(null);
    try {
      const [studRes, sessRes] = await Promise.all([
        api.get<StudentPaginatedResponse>('/students/', {
          params: { section_id: Number(selectedSection), limit: 100 },
        }),
        api.get<AttendanceSessionItem[]>('/attendance/sessions', {
          params: { section_id: Number(selectedSection) },
        }),
      ]);

      setStudents(studRes.data.items);
      const initialStatuses: Record<number, AttendanceStatusType> = {};
      studRes.data.items.forEach((s) => {
        initialStatuses[s.id] = 'PRESENT';
      });
      setStatuses(initialStatuses);
      setRemarks({});
      setSessions(sessRes.data);
    } catch {
      // handled gracefully
    }
  };

  useEffect(() => {
    loadRosterAndSessions();
  }, [selectedSection, isPrivileged]);

  const markAllPresent = () => {
    const next: Record<number, AttendanceStatusType> = {};
    students.forEach((s) => {
      next[s.id] = 'PRESENT';
    });
    setStatuses(next);
  };

  const handleSubmitAttendance = async () => {
    if (students.length === 0) return;
    setSubmitting(true);
    setFeedback(null);

    try {
      const payload: Record<string, unknown> = {
        section_id: Number(selectedSection),
        date: dateStr,
        period_number: period,
        records: students.map((s) => ({
          student_id: s.id,
          status: statuses[s.id] || 'PRESENT',
          remarks: remarks[s.id]?.trim() || null,
        })),
      };

      if (user?.role === 'ADMIN' && selectedStaffId) {
        payload.recorded_by_staff_id = Number(selectedStaffId);
      }

      await api.post('/attendance/mark', payload);
      setFeedback({
        type: 'success',
        text: `Attendance saved for ${students.length} student(s) on ${dateStr} (Period ${period}).`,
      });
      loadRosterAndSessions();
      const riskRes = await api.get<AtRiskStudent[]>('/attendance/at-risk');
      setAtRisk(riskRes.data);
    } catch (err: any) {
      setFeedback({
        type: 'error',
        text:
          err.response?.data?.detail ||
          'Failed to save attendance. Check if this period was already marked.',
      });
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="p-8 text-center text-sm text-slate-400">
        Loading attendance register...
      </div>
    );
  }

  if (!isPrivileged) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-8 shadow-sm">
        <h2 className="text-xl font-bold text-slate-900">
          Attendance Register
        </h2>
        <p className="text-sm text-slate-600 mt-2">
          Attendance recording is restricted to Faculty and Administrators.
          Students can check their attendance summaries on the mobile app.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Interactive Attendance Register
          </h1>
          <p className="text-sm text-slate-500">
            Record daily class roll calls directly into PostgreSQL/SQLite.
          </p>
        </div>

        <button
          type="button"
          onClick={markAllPresent}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-emerald-200 bg-emerald-50 hover:bg-emerald-100 text-emerald-700 text-sm font-semibold cursor-pointer"
        >
          <CheckCheck className="w-4 h-4" />
          Mark All Present
        </button>
      </div>

      {/* Controls */}
      <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-sm grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div>
          <label className="block text-xs font-semibold text-slate-500 mb-1">
            Class Section
          </label>
          <select
            value={selectedSection}
            onChange={(e) => setSelectedSection(e.target.value)}
            className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm bg-white"
          >
            {sections.map((sec) => (
              <option key={sec.id} value={sec.id}>
                Section {sec.name} ({sec.room_number || 'Room N/A'})
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-500 mb-1">
            Session Date
          </label>
          <div className="relative">
            <Calendar className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="date"
              value={dateStr}
              onChange={(e) => setDateStr(e.target.value)}
              className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 text-sm"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-500 mb-1">
            Period Number
          </label>
          <select
            value={period}
            onChange={(e) => setPeriod(Number(e.target.value))}
            className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm bg-white"
          >
            {[1, 2, 3, 4, 5, 6, 7, 8].map((p) => (
              <option key={p} value={p}>
                Period {p}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-500 mb-1">
            Recorded By (Faculty)
          </label>
          <select
            value={selectedStaffId}
            onChange={(e) => setSelectedStaffId(e.target.value)}
            disabled={user?.role === 'TEACHER'}
            className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm bg-white disabled:bg-slate-50"
          >
            {staffList.map((st) => (
              <option key={st.id} value={st.id}>
                {st.user.first_name} {st.user.last_name} ({st.employee_code})
              </option>
            ))}
          </select>
        </div>
      </div>

      {feedback && (
        <div
          className={`p-4 rounded-xl border text-sm flex items-center gap-2.5 ${
            feedback.type === 'success'
              ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
              : 'bg-rose-50 border-rose-200 text-rose-700'
          }`}
        >
          {feedback.type === 'success' ? (
            <CheckCircle2 className="w-4 h-4 shrink-0" />
          ) : (
            <AlertTriangle className="w-4 h-4 shrink-0" />
          )}
          <span>{feedback.text}</span>
        </div>
      )}

      {/* Roll Call Table */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
              <tr>
                <th className="px-6 py-3.5">Roll #</th>
                <th className="px-6 py-3.5">Student Name</th>
                <th className="px-6 py-3.5">Attendance Status</th>
                <th className="px-6 py-3.5">Remarks</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {students.length === 0 ? (
                <tr>
                  <td colSpan={4} className="px-6 py-8 text-center text-slate-500">
                    No students enrolled in this section yet.
                  </td>
                </tr>
              ) : (
                students.map((st) => {
                  const current = statuses[st.id] || 'PRESENT';
                  return (
                    <tr key={st.id} className="hover:bg-slate-50/70">
                      <td className="px-6 py-3.5 font-mono text-xs font-semibold text-indigo-600">
                        {st.enrollment_number}
                      </td>
                      <td className="px-6 py-3.5 font-medium text-slate-900">
                        {st.user.first_name} {st.user.last_name}
                      </td>
                      <td className="px-6 py-3.5">
                        <div className="inline-flex rounded-xl border border-slate-200 p-1 bg-slate-50 gap-1">
                          {(
                            [
                              { key: 'PRESENT', active: 'bg-emerald-600 text-white' },
                              { key: 'LATE', active: 'bg-amber-500 text-white' },
                              { key: 'EXCUSED', active: 'bg-blue-600 text-white' },
                              { key: 'ABSENT', active: 'bg-rose-600 text-white' },
                            ] as const
                          ).map((btn) => (
                            <button
                              key={btn.key}
                              type="button"
                              onClick={() =>
                                setStatuses((prev) => ({
                                  ...prev,
                                  [st.id]: btn.key,
                                }))
                              }
                              className={`px-2.5 py-1 rounded-lg text-xs font-semibold transition-colors cursor-pointer ${
                                current === btn.key
                                  ? btn.active
                                  : 'text-slate-600 hover:bg-slate-200/70'
                              }`}
                            >
                              {btn.key}
                            </button>
                          ))}
                        </div>
                      </td>
                      <td className="px-6 py-3.5">
                        <input
                          type="text"
                          value={remarks[st.id] || ''}
                          onChange={(e) =>
                            setRemarks((prev) => ({
                              ...prev,
                              [st.id]: e.target.value,
                            }))
                          }
                          placeholder="Optional note..."
                          className="w-full max-w-xs px-3 py-1.5 rounded-lg border border-slate-200 text-xs focus:outline-none focus:ring-2 focus:ring-indigo-500"
                        />
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>

        <div className="px-6 py-4 bg-slate-50 border-t border-slate-200 flex items-center justify-between">
          <span className="text-xs text-slate-500">
            {sessions.length} historical session(s) recorded for this section.
          </span>
          <button
            type="button"
            disabled={submitting || students.length === 0}
            onClick={handleSubmitAttendance}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white text-sm font-semibold shadow-sm cursor-pointer"
          >
            <Save className="w-4 h-4" />
            {submitting ? 'Saving Roll Call...' : 'Submit Attendance'}
          </button>
        </div>
      </div>

      {/* At-Risk Summary */}
      {atRisk.length > 0 && (
        <div className="bg-white rounded-2xl border border-rose-200 p-5 shadow-sm">
          <h3 className="text-sm font-bold text-rose-700 flex items-center gap-2 mb-3">
            <AlertTriangle className="w-4 h-4" />
            Students Below 75% Attendance ({atRisk.length})
          </h3>
          <div className="flex flex-wrap gap-2.5">
            {atRisk.map((item) => (
              <div
                key={item.student_id}
                className="px-3.5 py-2 rounded-xl bg-rose-50 border border-rose-200 text-xs"
              >
                <span className="font-bold text-slate-900">
                  {item.student_name}
                </span>{' '}
                <span className="font-mono text-slate-500">
                  ({item.enrollment_number})
                </span>{' '}
                <span className="font-bold text-rose-700 ml-1">
                  {item.attendance_percentage}%
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
