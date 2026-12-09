import "./globals.css";
import type { Metadata } from "next";

export const metadata: Metadata = { title: "Beep Support Inbox", description: "A transparent support-message tagging demo." };

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
