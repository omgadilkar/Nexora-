import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  GraduationCap,
  Users,
  CheckCircle2,
  Wallet,
  AlertTriangle,
  ArrowRight,
  BookOpen,
} from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { AtRiskStudent, DashboardMetrics } from '../types';

export const DashboardPage: React.FC = () => {
  const { user } = useAuth();
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null);
  const [atRisk, setAtRisk] = useState<AtRiskStudent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const isPrivileged = user?.role === 'ADMIN' || user?.role === 'TEACHER';

  useEffect(() => {
    const loadDashboard = async () => {
      if (!isPrivileged) {
        setLoading(false);
        return;
      }
      try {
        const [metricsRes, riskRes] = await Promise.all([
          api.get<DashboardMetrics>('/reports/dashboard-metrics'),
          api.get<AtRiskStudent[]>('/attendance/at-risk'),
        ]);
        setMetrics(metricsRes.data);
        setAtRisk(riskRes.data);
      } catch (err: any) {
        setError(
          err.response?.data?.detail || 'Failed to load dashboard metrics.'
        );
      } finally {
        setLoading(false);
      }
    };
    if (user) {
      loadDashboard();
    }
  }, [user, isPrivileged]);

  if (loading) {
    return (
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        {[1, 2, 3, 4].map((n) => (
          <div
            key={n}
            className="h-32 rounded-2xl bg-white border border-slate-200 animate-pulse"
          />
        ))}
      </div>
    );
  }

  if (!isPrivileged) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-8 shadow-sm space-y-4">
        <h1 className="text-2xl font-bold text-slate-900">
          Welcome back, {user?.first_name}!
        </h1>
        <p className="text-sm text-slate-600">
          You are signed in with the{' '}
          <span className="font-semibold text-indigo-600">{user?.role}</span>{' '}
          role. Use the sidebar to view your academic classes and timetable.
        </p>
        <Link
          to="/academics"
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-indigo-600 text-white text-sm font-semibold hover:bg-indigo-700"
        >
          View Classes & Subjects
          <ArrowRight className="w-4 h-4" />
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Page Title */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Executive Overview
          </h1>
          <p className="text-sm text-slate-500">
            Real-time institutional snapshot powered by NEXORA FastAPI.
          </p>
        </div>
        <Link
          to="/students"
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold shadow-sm"
        >
          Manage Students
          <ArrowRight className="w-4 h-4" />
        </Link>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">
          {error}
        </div>
      )}

      {/* 4 KPI Cards */}
      {metrics && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
          <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Total Students
              </span>
              <div className="p-2 rounded-xl bg-indigo-50 text-indigo-600">
                <GraduationCap className="w-5 h-5" />
              </div>
            </div>
            <div className="text-3xl font-bold text-slate-900 mt-3">
              {metrics.total_students}
            </div>
            <p className="text-xs text-slate-500 mt-1">
              Across {metrics.active_classes} active grade level(s)
            </p>
          </div>

          <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Attendance Rate
              </span>
              <div className="p-2 rounded-xl bg-emerald-50 text-emerald-600">
                <CheckCircle2 className="w-5 h-5" />
              </div>
            </div>
            <div className="text-3xl font-bold text-slate-900 mt-3">
              {metrics.attendance_rate}%
            </div>
            <p className="text-xs text-slate-500 mt-1">
              {metrics.at_risk_students_count} student(s) below 75%
            </p>
          </div>

          <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Fees Collected
              </span>
              <div className="p-2 rounded-xl bg-purple-50 text-purple-600">
                <Wallet className="w-5 h-5" />
              </div>
            </div>
            <div className="text-3xl font-bold text-slate-900 mt-3">
              ${metrics.total_fees_collected.toLocaleString()}
            </div>
            <p className="text-xs text-amber-600 font-medium mt-1">
              ${metrics.total_fees_pending.toLocaleString()} pending dues
            </p>
          </div>

          <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Faculty & Staff
              </span>
              <div className="p-2 rounded-xl bg-blue-50 text-blue-600">
                <Users className="w-5 h-5" />
              </div>
            </div>
            <div className="text-3xl font-bold text-slate-900 mt-3">
              {metrics.total_staff}
            </div>
            <p className="text-xs text-slate-500 mt-1">
              Active teaching personnel
            </p>
          </div>
        </div>
      )}

      {/* Lower Two-Column Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* At-Risk Students Table */}
        <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
          <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-rose-500" />
              <h3 className="text-base font-bold text-slate-900">
                Attendance Alerts (&lt;75%)
              </h3>
            </div>
            <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-rose-50 text-rose-700">
              {atRisk.length} Flagged
            </span>
          </div>

          {atRisk.length === 0 ? (
            <div className="p-8 text-center text-sm text-slate-500">
              All students are maintaining healthy attendance (&ge;75%).
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                  <tr>
                    <th className="px-6 py-3">Roll #</th>
                    <th className="px-6 py-3">Student</th>
                    <th className="px-6 py-3">Sessions</th>
                    <th className="px-6 py-3 text-right">Attendance</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {atRisk.map((item) => (
                    <tr key={item.student_id} className="hover:bg-slate-50">
                      <td className="px-6 py-3 font-mono text-xs font-semibold text-slate-600">
                        {item.enrollment_number}
                      </td>
                      <td className="px-6 py-3 font-medium text-slate-900">
                        {item.student_name}
                      </td>
                      <td className="px-6 py-3 text-slate-600">
                        {item.total_sessions}
                      </td>
                      <td className="px-6 py-3 text-right">
                        <span className="px-2.5 py-1 rounded-full text-xs font-bold bg-rose-100 text-rose-700">
                          {item.attendance_percentage}%
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Quick Actions Card */}
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-4">
          <h3 className="text-base font-bold text-slate-900">
            Quick Operations
          </h3>
          <div className="space-y-2.5">
            <Link
              to="/students"
              className="flex items-center justify-between p-3.5 rounded-xl border border-slate-200 hover:border-indigo-300 hover:bg-indigo-50/50 transition-colors"
            >
              <div className="flex items-center gap-3">
                <GraduationCap className="w-4 h-4 text-indigo-600" />
                <span className="text-sm font-medium">Student Directory</span>
              </div>
              <ArrowRight className="w-4 h-4 text-slate-400" />
            </Link>

            <Link
              to="/staff"
              className="flex items-center justify-between p-3.5 rounded-xl border border-slate-200 hover:border-indigo-300 hover:bg-indigo-50/50 transition-colors"
            >
              <div className="flex items-center gap-3">
                <Users className="w-4 h-4 text-indigo-600" />
                <span className="text-sm font-medium">Faculty Directory</span>
              </div>
              <ArrowRight className="w-4 h-4 text-slate-400" />
            </Link>

            <Link
              to="/academics"
              className="flex items-center justify-between p-3.5 rounded-xl border border-slate-200 hover:border-indigo-300 hover:bg-indigo-50/50 transition-colors"
            >
              <div className="flex items-center gap-3">
                <BookOpen className="w-4 h-4 text-indigo-600" />
                <span className="text-sm font-medium">
                  Classes & Subjects
                </span>
              </div>
              <ArrowRight className="w-4 h-4 text-slate-400" />
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
};
