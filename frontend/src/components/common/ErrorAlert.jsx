import { AlertCircle } from 'lucide-react';

export default function ErrorAlert({ message, className = '' }) {
  if (!message) return null;

  return (
    <div
      className={`alert alert-danger d-flex align-items-start gap-2 rounded-3 ${className}`}
      role="alert"
    >
      <AlertCircle size={18} className="flex-shrink-0 mt-1" />
      <div className="small">{message}</div>
    </div>
  );
}
