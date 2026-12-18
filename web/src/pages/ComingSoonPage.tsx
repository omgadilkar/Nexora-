import React from 'react';
import { Hammer } from 'lucide-react';

interface Props {
  title: string;
  description: string;
}

export const ComingSoonPage: React.FC<Props> = ({ title, description }) => {
  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center max-w-xl mx-auto mt-8 shadow-sm space-y-3">
      <div className="w-12 h-12 rounded-2xl bg-indigo-50 text-indigo-600 flex items-center justify-center mx-auto">
        <Hammer className="w-6 h-6" />
      </div>
      <h2 className="text-xl font-bold text-slate-900">{title}</h2>
      <p className="text-sm text-slate-600">{description}</p>
      <span className="inline-block px-3 py-1 rounded-full text-xs font-semibold bg-amber-50 text-amber-700 border border-amber-200">
        Scheduled for Week 7 (Sessions 31–32)
      </span>
    </div>
  );
};
