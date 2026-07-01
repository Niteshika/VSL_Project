export const metadata = {
  title: "VSL Script Generator",
  description: "AI-powered Video Sales Letter generator",
}

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body style={{ margin: 0, background: "#f9fafb", minHeight: "100vh" }}>
        {children}
      </body>
    </html>
  )
}
