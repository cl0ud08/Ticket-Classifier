export default function PriorityBadge({ priority }) {
  if (!priority) return <span className="badge">No priority</span>;
  return <span className={`badge ${priority.toLowerCase()}`}>{priority}</span>;
}
