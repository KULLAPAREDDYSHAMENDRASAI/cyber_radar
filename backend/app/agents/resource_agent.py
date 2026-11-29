"""Learning resource recommendation engine with verified official URLs only."""
from typing import List

VERIFIED_RESOURCES_CATALOG: dict[str, list[dict[str, str]]] = {
    "Ethical Hacking": [
        {
            "resource_name": "TryHackMe",
            "resource_url": "https://tryhackme.com/",
            "resource_description": "Interactive guided cybersecurity labs covering ethical hacking, Linux, and offensive fundamentals.",
            "preparation_topic": "Hands-on Ethical Hacking Labs",
        },
        {
            "resource_name": "Hack The Box",
            "resource_url": "https://www.hackthebox.com/",
            "resource_description": "Realistic penetration testing labs and challenge machines for skill progression.",
            "preparation_topic": "Practical Machine Exploitation",
        },
        {
            "resource_name": "Kali Linux Documentation",
            "resource_url": "https://www.kali.org/docs/",
            "resource_description": "Official documentation for Kali Linux security assessment environment and tooling.",
            "preparation_topic": "Security Toolkit Setup",
        },
    ],
    "Penetration Testing": [
        {
            "resource_name": "Hack The Box Academy",
            "resource_url": "https://academy.hackthebox.com/",
            "resource_description": "Structured offensive security modules covering enumeration, pivoting, and reporting.",
            "preparation_topic": "Penetration Testing Methodology",
        },
        {
            "resource_name": "Nmap Official Documentation",
            "resource_url": "https://nmap.org/book/man.html",
            "resource_description": "Official Nmap reference guide for host discovery, port scanning, and NSE scripting.",
            "preparation_topic": "Network Enumeration",
        },
    ],
    "Web Application Security": [
        {
            "resource_name": "PortSwigger Web Security Academy",
            "resource_url": "https://portswigger.net/web-security",
            "resource_description": "Free interactive labs covering SQLi, XSS, SSRF, CSRF, authentication, and API security.",
            "preparation_topic": "Web Vulnerability Exploitation",
        },
        {
            "resource_name": "OWASP Top 10 & Documentation",
            "resource_url": "https://owasp.org/www-project-top-ten/",
            "resource_description": "Industry-standard reference for critical web application security risks and mitigations.",
            "preparation_topic": "OWASP Top 10 Risks",
        },
    ],
    "Application Security": [
        {
            "resource_name": "OWASP Cheat Sheet Series",
            "resource_url": "https://cheatsheetseries.owasp.org/",
            "resource_description": "Concise defensive application security checklists for developers and AppSec engineers.",
            "preparation_topic": "Secure Coding & ASVS",
        },
        {
            "resource_name": "PortSwigger Web Security Academy",
            "resource_url": "https://portswigger.net/web-security",
            "resource_description": "Hands-on interactive AppSec vulnerability labs.",
            "preparation_topic": "Application Security Testing",
        },
    ],
    "Network Security": [
        {
            "resource_name": "Wireshark Documentation",
            "resource_url": "https://www.wireshark.org/docs/",
            "resource_description": "Official user guides and protocol dissection manuals for deep packet inspection.",
            "preparation_topic": "Packet Capture & Protocol Analysis",
        },
        {
            "resource_name": "Nmap Official Documentation",
            "resource_url": "https://nmap.org/docs.html",
            "resource_description": "Comprehensive documentation for network discovery and security auditing.",
            "preparation_topic": "Network Scanning & Mapping",
        },
    ],
    "Capture The Flag competitions": [
        {
            "resource_name": "picoCTF",
            "resource_url": "https://picoctf.org/",
            "resource_description": "Beginner-to-intermediate CTF practice platform with crypto, web, pwn, and forensics challenges.",
            "preparation_topic": "CTF Problem Solving",
        },
        {
            "resource_name": "CTFtime Archive & Writeups",
            "resource_url": "https://ctftime.org/writeups",
            "resource_description": "Community CTF writeups and solution methodologies across Jeopardy and Attack-Defense events.",
            "preparation_topic": "CTF Strategy & Writeups",
        },
    ],
    "Digital Forensics": [
        {
            "resource_name": "Autopsy User Documentation",
            "resource_url": "https://sleuthkit.org/autopsy/docs/user-docs/",
            "resource_description": "Official manual for disk image triage, artifact extraction, and timeline forensics.",
            "preparation_topic": "Digital Forensic Triage",
        },
        {
            "resource_name": "The Sleuth Kit Documentation",
            "resource_url": "https://www.sleuthkit.org/sleuthkit/docs.php",
            "resource_description": "Command-line forensic filesystem and volume analysis documentation.",
            "preparation_topic": "Filesystem Forensics",
        },
    ],
    "Cloud Security": [
        {
            "resource_name": "AWS Security Learning",
            "resource_url": "https://aws.amazon.com/training/learn-about/security/",
            "resource_description": "Official AWS cloud security learning paths covering IAM, KMS, and detection.",
            "preparation_topic": "AWS Cloud Security",
        },
        {
            "resource_name": "Microsoft Learn Security",
            "resource_url": "https://learn.microsoft.com/en-us/training/security/",
            "resource_description": "Official Microsoft cloud security, identity, and Defender training modules.",
            "preparation_topic": "Cloud Identity & Architecture",
        },
    ],
    "Malware Analysis": [
        {
            "resource_name": "Malware Traffic Analysis",
            "resource_url": "https://www.malware-traffic-analysis.net/",
            "resource_description": "Real-world PCAP exercises for analyzing malware C2 traffic and infections.",
            "preparation_topic": "Malware Network Forensics",
        },
        {
            "resource_name": "REMnux Documentation",
            "resource_url": "https://docs.remnux.org/",
            "resource_description": "Official guide for the REMnux Linux toolkit for reverse-engineering malicious software.",
            "preparation_topic": "Static & Dynamic Malware Triage",
        },
    ],
    "Reverse Engineering": [
        {
            "resource_name": "OpenSecurityTraining2",
            "resource_url": "https://ost2.fyi/",
            "resource_description": "Free deep technical courses on x86/x64 assembly, binary analysis, and reverse engineering.",
            "preparation_topic": "Binary & Assembly Fundamentals",
        },
        {
            "resource_name": "REMnux Documentation",
            "resource_url": "https://docs.remnux.org/",
            "resource_description": "Reverse engineering toolset and sandbox analysis documentation.",
            "preparation_topic": "Binary Analysis Tooling",
        },
    ],
    "Default": [
        {
            "resource_name": "OWASP Foundation Projects",
            "resource_url": "https://owasp.org/projects/",
            "resource_description": "Open-source security standards, tools, and educational documentation.",
            "preparation_topic": "Core Security Foundations",
        },
        {
            "resource_name": "TryHackMe Learning Paths",
            "resource_url": "https://tryhackme.com/hacktivities",
            "resource_description": "Structured interactive rooms for offensive and defensive cybersecurity tracks.",
            "preparation_topic": "Guided Practical Labs",
        },
    ],
}


def recommend_resources_for_event(category: str, event_title: str, topics: list[str]) -> List[dict[str, str]]:
    """Return 2-3 verified official learning resources tailored to the event."""
    selected = list(VERIFIED_RESOURCES_CATALOG.get(category, []))
    if not selected:
        # Map related categories cleanly
        cat_l = (category or "").lower()
        if "bug bounty" in cat_l or "web" in cat_l:
            selected = list(VERIFIED_RESOURCES_CATALOG["Web Application Security"])
        elif "ctf" in cat_l or "crypto" in cat_l:
            selected = list(VERIFIED_RESOURCES_CATALOG["Capture The Flag competitions"])
        elif "soc" in cat_l or "siem" in cat_l or "blue" in cat_l or "incident" in cat_l:
            selected = list(
                VERIFIED_RESOURCES_CATALOG["Network Security"]
                + VERIFIED_RESOURCES_CATALOG["Malware Analysis"][:1]
            )
        elif "red" in cat_l or "pentest" in cat_l:
            selected = list(VERIFIED_RESOURCES_CATALOG["Penetration Testing"])
        else:
            selected = list(VERIFIED_RESOURCES_CATALOG["Default"])

    topic_hint = topics[0] if topics else category
    out: list[dict[str, str]] = []
    for item in selected[:3]:
        out.append(
            {
                "resource_name": item["resource_name"],
                "resource_url": item["resource_url"],
                "resource_description": item["resource_description"],
                "relevance_to_event": f"Directly prepares participants for {event_title} ({category}).",
                "preparation_topic": topic_hint or item["preparation_topic"],
            }
        )
    return out
