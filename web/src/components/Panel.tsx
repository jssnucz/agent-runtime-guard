export default function Panel({
  title,
  tag,
  children,
}: {
  title: string;
  tag?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <section className="overflow-hidden rounded-xl border border-white/10 bg-panel/90 backdrop-blur-xl transition-colors hover:border-cyan/20">
      <div className="flex items-center justify-between border-b border-white/10 px-4 py-3">
        <h2 className="flex items-center gap-2 text-[13px] font-semibold">
          <span className="h-3 w-[3px] rounded bg-cyan" />
          {title}
        </h2>
        <span className="rounded-full border border-white/10 px-2 py-0.5 font-mono text-[10px] text-t3">
          {tag}
        </span>
      </div>
      {children}
    </section>
  );
}
