const phases = [
  ["Read-only intake", "GitHub archives or ZIP files go to temporary, memory-backed storage."],
  ["Temporary storage", "Per-project AES-256 keys encrypt the source snapshot."],
  ["Isolated analysis", "The gVisor container runs without outbound internet access."],
  ["Source purge", "Scratch volumes are unmounted and wiped when the report is generated."],
];

export function DiagramDataLifecycle() {
  return (
    <ol className="phases">
      {phases.map(([title, copy], i) => (
        <li key={title}>
          <code>0{i + 1}</code>
          <h3>{title}</h3>
          <p>{copy}</p>
        </li>
      ))}
    </ol>
  );
}
