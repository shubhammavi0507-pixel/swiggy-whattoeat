import Link from "next/link";
export default function Missing() {
  return (
    <>
      <h1 className="text-2xl font-bold">Page not found</h1>
      <Link className="inline-block py-4 underline" href="/">
        Back home
      </Link>
    </>
  );
}
