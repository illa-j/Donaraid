'use client';

import Link from 'next/link';
import { DashIcon } from '../../_components/DashIcon';
import { PageHeader } from '../../_components/PageHeader';
import { AnimationGeneratorForm } from './_components/AnimationGeneratorForm';
import { AnimationLibrary } from './_components/AnimationLibrary';

export default function AnimationsPage() {
  return (
    <div>
      <PageHeader
        eyebrow="Library"
        title="Animations"
        description="Generate new clips for your characters and manage the animation library. Each clip can later be mapped to a gift or stream moment."
        actions={
          <Link
            href="/dashboard/generations"
            className="dash-btn dash-btn--secondary"
          >
            <DashIcon name="generations" size={16} />
            View generations
          </Link>
        }
      />
      <section className="dash-card mb-6 p-5">
        <h2 className="text-[18px] font-extrabold text-ink">
          Generate an animation
        </h2>
        <AnimationGeneratorForm />
      </section>
      <AnimationLibrary />
    </div>
  );
}
