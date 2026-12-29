const COLOURS = ["#ffc21f", "#ff5d5d", "#ffffff", "#6f8bff", "#2fc58a"];

/** One burst when a student gets there. Give it a new key to fire again. */
export function Confetti() {
  return (
    <div aria-hidden="true" className="pointer-events-none absolute inset-x-0 top-24 z-20">
      {Array.from({ length: 44 }, (_, n) => {
        const angle = (n / 44) * Math.PI * 2;
        const reach = 130 + ((n * 67) % 150);
        const style = {
          background: COLOURS[n % COLOURS.length],
          "--x": `${Math.round(Math.cos(angle) * reach)}px`,
          "--y": `${Math.round(Math.sin(angle) * reach * 0.75 + 130)}px`,
          "--r": `${(n * 137) % 720}deg`,
          "--wait": `${(n % 5) * 22}ms`,
        } as React.CSSProperties;
        return <span key={n} className="confetti" style={style} />;
      })}
    </div>
  );
}
