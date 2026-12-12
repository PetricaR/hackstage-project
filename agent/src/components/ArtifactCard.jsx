import React from 'react';
import { Download, ExternalLink, FileSpreadsheet, FileText, FolderOpen } from 'lucide-react';
import { hostLabel } from '../lib/format.js';
import { cx } from './ui.jsx';

function describe(artifact) {
  const url = (artifact.url || '').toLowerCase();
  if (artifact.kind === 'pdf' || /\.pdf(\?|$)/.test(url)) {
    return { icon: FileText, type: 'Raport PDF', tone: 'bg-error-container text-on-error-container', download: true };
  }
  if (artifact.kind === 'docx' || /\.docx?(\?|$)/.test(url)) {
    return { icon: FileText, type: 'Document Word', tone: 'bg-primary-container text-on-primary-container', download: true };
  }
  if (artifact.kind === 'drive' || url.includes('drive.google.com') || url.includes('docs.google.com')) {
    return { icon: FolderOpen, type: 'Google Drive', tone: 'bg-success-container text-on-success-container', download: false };
  }
  return {
    icon: FileSpreadsheet,
    type: artifact.kind === 'report' ? 'Raport' : hostLabel(artifact.url) || 'Fișier',
    tone: 'bg-surface-container-highest text-on-surface-variant',
    download: true,
  };
}

export function ArtifactCard({ artifact }) {
  const meta = describe(artifact);
  const Icon = meta.icon;
  const ActionIcon = meta.download ? Download : ExternalLink;
  const title = artifact.title || 'Document generat';
  const body = (
    <>
      <span className={cx('flex h-10 w-10 shrink-0 items-center justify-center rounded-xl', meta.tone)}>
        <Icon aria-hidden="true" className="h-5 w-5" />
      </span>
      <span className="min-w-0 flex-1">
        <span className="block truncate text-title-sm text-on-surface">{title}</span>
        <span className="block truncate text-body-sm text-on-surface-variant">
          {artifact.url ? meta.type : `${meta.type} · link indisponibil`}
        </span>
      </span>
      {artifact.url && (
        <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-on-surface-variant transition-colors group-hover:bg-on-surface/8 group-hover:text-primary">
          <ActionIcon aria-hidden="true" className="h-[18px] w-[18px]" />
        </span>
      )}
    </>
  );

  const className =
    'group flex items-center gap-3 rounded-2xl border border-outline-variant/80 bg-surface p-3.5 transition-all duration-200 ease-standard';

  if (!artifact.url) return <div className={cx(className, 'opacity-70')}>{body}</div>;

  return (
    <a
      href={artifact.url}
      target="_blank"
      rel="noopener noreferrer"
      className={cx(className, 'hover:-translate-y-0.5 hover:border-primary/40 hover:bg-surface-container-low hover:shadow-elevation-1')}
    >
      {body}
      <span className="sr-only">({meta.download ? 'deschide sau descarcă' : 'deschide'} într-o filă nouă)</span>
    </a>
  );
}
