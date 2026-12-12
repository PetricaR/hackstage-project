import React, { memo, useState } from 'react';
import { Building2, Calculator, Camera, Clock, ExternalLink, MapPin, TrainFront, TrendingDown } from 'lucide-react';
import {
  daysLabel,
  floorLabel,
  formatArea,
  formatDistance,
  formatEur,
  hostLabel,
  pricePerSqm,
  sellerLabel,
} from '../lib/format.js';
import { cx } from './ui.jsx';

function Tag({ icon: Icon, tone, tooltip, children }) {
  return (
    <li
      data-tooltip={tooltip}
      className={cx(
        'inline-flex h-5 items-center gap-1 rounded-md px-1.5 text-label-sm',
        tone || 'bg-surface-container-high text-on-surface-variant'
      )}
    >
      {Icon && <Icon aria-hidden="true" className="h-3 w-3" />}
      {children}
    </li>
  );
}

function capitalize(text) {
  const s = String(text || '').trim();
  return s ? s[0].toUpperCase() + s.slice(1) : '';
}

export const PropertyCard = memo(function PropertyCard({ item, onAppraise, compact = false, headingLevel = 4 }) {
  const Heading = `h${headingLevel}`;
  const [imgFailed, setImgFailed] = useState(false);
  const price = formatEur(item.price_eur);
  const oldPrice = Number(item.old_price_eur) > Number(item.price_eur) ? formatEur(item.old_price_eur) : null;
  const dropPct = Number(item.price_drop_pct);
  const ppsqm = pricePerSqm(item);
  const area = item.location || item.area || '';
  const metro = formatDistance(item.metro_distance_m);
  const photo = !imgFailed ? item.thumbnail || item.photo || '' : '';
  const photoCount = Number(item.photo_count);
  const url = item.url || '';
  const source = item.source_portal || (url ? hostLabel(url) : null);
  const title = item.title || (item.id ? `Proprietate #${item.id}` : 'Proprietate');
  const seller = sellerLabel(item.seller_type);
  const days = daysLabel(item.days_on_market);

  const specs = [
    item.rooms ? `${item.rooms} cam.` : null,
    formatArea(item.usable_sqm ?? item.surface_sqm),
    capitalize(item.layout) || null,
    floorLabel(item.floor, item.floors_total),
    item.year_built ? String(item.year_built) : null,
  ].filter(Boolean);

  const dropped = Number.isFinite(dropPct) && dropPct > 0;
  const tags = [
    dropped || item.price_dropped ? (
      <Tag key="drop" icon={TrendingDown} tone="bg-success-container text-on-success-container">
        {dropped ? `−${dropPct.toLocaleString('ro-RO', { maximumFractionDigits: 1 })}%` : 'Preț redus'}
      </Tag>
    ) : null,
    item.commission_zero ? (
      <Tag key="commission" tone="bg-success-container text-on-success-container">
        Comision 0%
      </Tag>
    ) : null,
    item.is_new_build ? (
      <Tag key="new" tone="bg-primary-container text-on-primary-container">
        Bloc nou
      </Tag>
    ) : null,
    seller ? (
      <Tag
        key="seller"
        tone={seller === 'Proprietar' ? 'bg-secondary-container text-on-secondary-container' : undefined}
      >
        {seller}
      </Tag>
    ) : null,
    days ? (
      <Tag key="days" icon={Clock} tooltip={`Pe piață de ${days}`}>
        {days}
      </Tag>
    ) : null,
  ].filter(Boolean);

  const Thumb = url ? 'a' : 'div';

  return (
    <article className="group flex gap-3 rounded-2xl border border-outline-variant/70 bg-surface p-2 transition-colors duration-200 ease-standard hover:border-outline hover:bg-surface-container-lowest">
      {/* The title link and the button below are the keyboard path; the photo is a mouse shortcut. */}
      <Thumb
        {...(url ? { href: url, target: '_blank', rel: 'noopener noreferrer', tabIndex: -1, 'aria-hidden': true } : {})}
        className={cx(
          'relative shrink-0 self-stretch overflow-hidden rounded-xl bg-surface-container-high',
          compact ? 'min-h-[5.5rem] w-24' : 'min-h-[6.5rem] w-28 sm:w-36'
        )}
      >
        {photo ? (
          <img
            src={photo}
            alt=""
            width={288}
            height={216}
            loading="lazy"
            decoding="async"
            referrerPolicy="no-referrer"
            onError={() => setImgFailed(true)}
            className="absolute inset-0 h-full w-full object-cover transition-transform duration-300 ease-standard group-hover:scale-[1.04]"
          />
        ) : (
          <Building2 aria-hidden="true" className="absolute left-1/2 top-1/2 h-7 w-7 -translate-x-1/2 -translate-y-1/2 text-on-surface-variant/60" />
        )}
        {source && (
          <span className="absolute left-1.5 top-1.5 max-w-[calc(100%-0.75rem)] truncate rounded-md bg-surface/90 px-1.5 text-label-sm text-on-surface backdrop-blur">
            {source}
          </span>
        )}
        {photo && photoCount > 1 && (
          <span className="absolute bottom-1.5 right-1.5 inline-flex items-center gap-0.5 rounded-md bg-inverse-surface/75 px-1 text-label-sm tabular-nums text-inverse-on-surface">
            <Camera aria-hidden="true" className="h-3 w-3" />
            {photoCount}
          </span>
        )}
      </Thumb>

      <div className="flex min-w-0 flex-1 flex-col gap-1 py-0.5 pr-0.5">
        <p className="flex flex-wrap items-baseline gap-x-2">
          <span className="text-title-md font-semibold tracking-tight text-on-surface">{price || 'Preț la cerere'}</span>
          {oldPrice && <s className="text-body-sm text-on-surface-variant">{oldPrice}</s>}
          {ppsqm && <span className="text-body-sm tabular-nums text-on-surface-variant">{ppsqm}</span>}
        </p>

        <Heading className="truncate text-body-md font-medium text-on-surface" data-tooltip={title}>
          {url ? (
            <a href={url} target="_blank" rel="noopener noreferrer" className="hover:text-primary hover:underline">
              {title}
            </a>
          ) : (
            title
          )}
        </Heading>

        {(area || metro) && (
          <p className="flex min-w-0 items-center gap-2 text-body-sm text-on-surface-variant">
            {area && (
              <span className="flex min-w-0 items-center gap-1">
                <MapPin aria-hidden="true" className="h-3.5 w-3.5 shrink-0" />
                <span className="truncate">{area}</span>
              </span>
            )}
            {metro && (
              <span className="inline-flex shrink-0 items-center gap-1 text-success">
                <TrainFront aria-hidden="true" className="h-3.5 w-3.5" />
                {metro}
                <span className="sr-only"> până la metrou</span>
              </span>
            )}
          </p>
        )}

        {specs.length > 0 && (
          <ul
            role="list"
            aria-label="Caracteristici"
            className="flex flex-wrap items-center text-body-sm text-on-surface"
          >
            {/* The dot trails its item, so a wrapped line never starts with one. */}
            {specs.map((spec, idx) => (
              <li
                key={idx}
                className="whitespace-nowrap [&:not(:last-child)]:after:mx-1.5 [&:not(:last-child)]:after:text-outline [&:not(:last-child)]:after:content-['·']"
              >
                {spec}
              </li>
            ))}
          </ul>
        )}

        <div className="mt-auto flex flex-wrap items-center gap-1 pt-0.5">
          {tags.length > 0 && (
            <ul role="list" aria-label="Detalii ofertă" className="flex flex-wrap items-center gap-1">
              {tags}
            </ul>
          )}
          <div className="ml-auto flex items-center gap-0.5">
            {url && (
              <a
                href={url}
                target="_blank"
                rel="noopener noreferrer"
                data-tooltip={`Vezi anunțul pe ${source || 'site'}`}
                aria-label={`Vezi anunțul „${title}” pe ${source || 'site'}`}
                className="inline-flex h-7 w-7 items-center justify-center rounded-full text-primary transition-colors hover:bg-primary/10"
              >
                <ExternalLink aria-hidden="true" className="h-3.5 w-3.5" />
              </a>
            )}
            {(item.id || url) && onAppraise && (
              <button
                type="button"
                onClick={() => onAppraise(item.id || url)}
                aria-label={`Evaluează „${title}”`}
                className="inline-flex h-7 items-center gap-1 rounded-full bg-secondary-container px-2.5 text-label-md text-on-secondary-container transition-shadow hover:shadow-elevation-1"
              >
                <Calculator aria-hidden="true" className="h-3.5 w-3.5" />
                Evaluează
              </button>
            )}
          </div>
        </div>
      </div>
    </article>
  );
});
