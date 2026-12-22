"use client";
export default function GlobalError() {
  return (
    <html lang="en">
      <body>
        <p role="alert">Unable to open WhatToEat.</p>
        <button onClick={() => window.location.reload()}>Reload page</button>
      </body>
    </html>
  );
}
