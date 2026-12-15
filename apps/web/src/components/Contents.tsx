"use client";

import { useEffect, useState } from "react";

export function Contents({ sections }: { sections: { id: string; title: string }[] }) {
  const [active, setActive] = useState(sections[0]?.id);
  useEffect(() => {
    const targets = sections.map((s) => document.getElementById(s.id)).filter((el) => el !== null);
    let frame = 0;
    function track() {
      frame = 0;
      const visible = targets.filter((el) => el.getBoundingClientRect().top <= 120);
      const bottom = window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 2;
      setActive((bottom ? targets.at(-1) : visible.at(-1) || targets[0])?.id || "");
    }
    function queue() {
      if (!frame) frame = requestAnimationFrame(track);
    }
    track();
    window.addEventListener("scroll", queue, { passive: true });
    window.addEventListener("resize", queue);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("scroll", queue);
      window.removeEventListener("resize", queue);
    };
  }, [sections]);
  return (
    <nav className="contents" aria-label="On this page">
      <strong>On this page</strong>
      {sections.map(({ id, title }) => (
        <a key={id} href={"#" + id} aria-current={id === active ? "location" : undefined}>
          {title}
        </a>
      ))}
    </nav>
  );
}
