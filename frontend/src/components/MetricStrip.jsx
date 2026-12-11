import clsx from 'clsx';

export default function MetricStrip({ items = [], loading = false, columns = 4 }) {
  const gridClass = {
    3: 'sm:grid-cols-3',
    4: 'sm:grid-cols-2 xl:grid-cols-4',
    5: 'sm:grid-cols-2 xl:grid-cols-5',
    7: 'sm:grid-cols-2 xl:grid-cols-7',
  }[columns] || 'sm:grid-cols-2 xl:grid-cols-4';

  return (
    <section className={clsx('grid border-y border-border bg-bg-card', gridClass)}>
      {items.map((item, index) => (
        <div
          key={item.label}
          className={clsx(
            'min-w-0 px-4 py-3.5',
            index > 0 && 'border-t border-border sm:border-l sm:border-t-0'
          )}
        >
          <p className="truncate text-[11px] font-medium text-text-secondary">{item.label}</p>
          {loading ? (
            <div className="skeleton mt-2 h-6 w-16" />
          ) : (
            <div className="mt-1 flex items-baseline gap-1.5">
              <span className={clsx('text-xl font-semibold tabular-nums', item.tone || 'text-text-primary')}>
                {item.value}
              </span>
              {item.detail && <span className="text-[10px] text-text-secondary">{item.detail}</span>}
            </div>
          )}
        </div>
      ))}
    </section>
  );
}
