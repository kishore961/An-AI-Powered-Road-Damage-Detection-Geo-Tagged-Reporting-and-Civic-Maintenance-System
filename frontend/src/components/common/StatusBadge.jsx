export default function StatusBadge({ variant = 'teal', children }) {
  const variantClass = {
    green: 'rc-badge-green',
    teal: 'rc-badge-teal',
    navy: 'rc-badge-navy',
    amber: 'rc-badge-amber',
    red: 'rc-badge-red',
  }[variant] || 'rc-badge-teal';

  return <span className={`rc-badge ${variantClass}`}>{children}</span>;
}
