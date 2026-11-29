export function formatDateInTz(iso: string | null | undefined, tz: string = 'Asia/Kolkata'): string {
  if (!iso) return 'Not specified';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return 'Not specified';
  try {
    return new Intl.DateTimeFormat('en-IN', {
      timeZone: tz,
      day: '2-digit',
      month: 'short',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
      hour12: true,
    }).format(date);
  } catch {
    return date.toLocaleString();
  }
}

export function isUrgentDeadline(iso: string | null | undefined): boolean {
  if (!iso) return false;
  const dl = new Date(iso).getTime();
  const now = Date.now();
  return dl > now && dl - now <= 7 * 24 * 60 * 60 * 1000;
}

export function safeExternalHref(url: string | null | undefined): string | undefined {
  if (!url) return undefined;
  try {
    const parsed = new URL(url.trim());
    if (parsed.protocol === 'http:' || parsed.protocol === 'https:') {
      return parsed.toString();
    }
  } catch {
    return undefined;
  }
  return undefined;
}

export function verificationTextColor(status: string): string {
  switch (status) {
    case 'Verified':
      return 'text-[#00BFFF]';
    case 'Partially Verified':
      return 'text-amber-400';
    case 'Cancelled':
    case 'Postponed':
      return 'text-[#FF1744]';
    default:
      return 'text-[#888888]';
  }
}

export const CYBER_CATEGORIES = [
  'Ethical Hacking',
  'Penetration Testing',
  'Network Security',
  'Web Application Security',
  'Application Security',
  'Cloud Security',
  'Digital Forensics',
  'Malware Analysis',
  'Reverse Engineering',
  'Cryptography',
  'Vulnerability Assessment',
  'Bug Bounty Hunting',
  'Capture The Flag competitions',
  'Security Operations Centre',
  'SIEM and Threat Intelligence',
  'Incident Response',
  'Red Teaming',
  'Blue Teaming',
  'Purple Teaming',
  'OSINT',
  'Cybersecurity Research',
  'AI Security',
  'IoT Security',
  'Blockchain Security',
  'Security Awareness',
  'Cybersecurity Hackathons',
  'Cybersecurity Internships and Student Competitions',
];
