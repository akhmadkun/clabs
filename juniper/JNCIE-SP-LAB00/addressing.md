# Compact physical links and LAB00 addressing

All core loopbacks: Rn = n.n.n.n/32, IPv6 2001:db8:ffff::n/128. AS 65000; R3 is RR. S1 is management-only in LAB00.

| Link | Endpoint A | Endpoint B | IPv4 A/B | IPv6 A/B |
|---|---|---|---|---|
| R1–R2 | ge-0/0/0 / eth1 | ge-0/0/0 / eth1 | 10.10.12.1 / .2 (/30) | 2001:db8:12::1 / ::2 (/64) |
| R1–R2 spare | ge-0/0/1 / eth2 | ge-0/0/1 / eth2 | Reserved for AE | — |
| R1–R3 | ge-0/0/2 / eth3 | ge-0/0/0 / eth1 | 10.10.13.1 / .2 (/30) | 2001:db8:13::1 / ::2 (/64) |
| R2–R4 | ge-0/0/2 / eth3 | ge-0/0/0 / eth1 | 10.10.24.1 / .2 (/30) | 2001:db8:24::1 / ::2 (/64) |
| R3–R4 | ge-0/0/1 / eth2 | ge-0/0/1 / eth2 | 10.10.34.1 / .2 (/30) | 2001:db8:34::1 / ::2 (/64) |
| R3–R5 | ge-0/0/2 / eth3 | ge-0/0/0 / eth1 | 10.10.35.1 / .2 (/30) | 2001:db8:35::1 / ::2 (/64) |
| R4–R6 | ge-0/0/2 / eth3 | ge-0/0/0 / eth1 | 10.10.46.1 / .2 (/30) | 2001:db8:46::1 / ::2 (/64) |
| R5–R6 | ge-0/0/1 / eth2 | ge-0/0/1 / eth2 | 10.10.56.1 / .2 (/30) | 2001:db8:56::1 / ::2 (/64) |
| R2–R5 | ge-0/0/3 / eth4 | ge-0/0/2 / eth3 | 10.10.25.1 / .2 (/30) | 2001:db8:25::1 / ::2 (/64) |
| R1–H1 | ge-0/0/4 / eth5 | h1:eth1 | 198.18.1.1 / .2 (/24) | — |
| R2–H1 | ge-0/0/4 / eth5 | h1:eth2 | Reserved access | — |
| R5–H2 | ge-0/0/4 / eth5 | h2:eth1 | 198.18.2.1 / .2 (/24) | — |
| R6–H2 | ge-0/0/4 / eth5 | h2:eth2 | Reserved access | — |
