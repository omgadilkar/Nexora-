import React, { useEffect, useState } from 'react';
import { Calendar, Layers, BookOpen } from 'lucide-react';
import { api } from '../services/api';
import { AcademicYear, SchoolClass, Section, Subject } from '../types';

export const AcademicsPage: React.FC = () => {
  const [years, setYears] = useState<AcademicYear[]>([]);
  const [classes, setClasses] = useState<SchoolClass[]>([]);
  const [sections, setSections] = useState<Section[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const loadStructure = async () => {
      try {
        const [yRes, cRes, secRes, subRes] = await Promise.all([
          api.get<AcademicYear[]>('/academics/academic-years'),
          api.get<SchoolClass[]>('/academics/classes'),
          api.get<Section[]>('/academics/sections'),
          api.get<Subject[]>('/academics/subjects'),
        ]);
        setYears(yRes.data);
        setClasses(cRes.data);
        setSections(secRes.data);
        setSubjects(subRes.data);
      } finally {
        setLoading(false);
      }
    };
    loadStructure();
  }, []);

  if (loading) {
    return (
      <div className="p-8 text-center text-sm text-slate-400">
        Loading academic structure...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">
          Academic Structure & Curriculum
        </h1>
        <p className="text-sm text-slate-500">
          Live institution hierarchy synced from PostgreSQL/SQLite.
        </p>
      </div>

      {/* Academic Years */}
      <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm space-y-3">
        <div className="flex items-center gap-2 text-sm font-bold text-slate-800">
          <Calendar className="w-4 h-4 text-indigo-600" />
          Academic Years
        </div>
        <div className="flex flex-wrap gap-3">
          {years.map((y) => (
            <div
              key={y.id}
              className="px-4 py-2.5 rounded-xl border border-slate-200 bg-slate-50 text-sm"
            >
              <span className="font-bold text-slate-900">{y.name}</span>
              <span className="text-xs text-slate-500 ml-2">
                ({y.start_date} → {y.end_date})
              </span>
              {y.is_current && (
                <span className="ml-2 px-2 py-0.5 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-700">
                  Current
                </span>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Classes & Sections */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm space-y-3">
          <div className="flex items-center gap-2 text-sm font-bold text-slate-800">
            <Layers className="w-4 h-4 text-indigo-600" />
            Classes & Sections
          </div>
          <div className="space-y-3">
            {classes.map((cls) => {
              const clsSections = sections.filter((s) => s.class_id === cls.id);
              return (
                <div
                  key={cls.id}
                  className="p-3.5 rounded-xl border border-slate-200"
                >
                  <div className="font-bold text-slate-900">{cls.name}</div>
                  <div className="flex flex-wrap gap-2 mt-2">
                    {clsSections.map((sec) => (
                      <span
                        key={sec.id}
                        className="px-2.5 py-1 rounded-lg bg-indigo-50 text-indigo-700 text-xs font-semibold"
                      >
                        Section {sec.name}{' '}
                        {sec.room_number ? `(${sec.room_number})` : ''}
                      </span>
                    ))}
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm space-y-3">
          <div className="flex items-center gap-2 text-sm font-bold text-slate-800">
            <BookOpen className="w-4 h-4 text-indigo-600" />
            Curricular Subjects
          </div>
          <div className="divide-y divide-slate-100">
            {subjects.map((sub) => (
              <div
                key={sub.id}
                className="py-2.5 flex items-center justify-between text-sm"
              >
                <span className="font-medium text-slate-900">{sub.name}</span>
                <span className="font-mono text-xs font-semibold px-2 py-0.5 rounded bg-slate-100 text-slate-700">
                  {sub.code}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
