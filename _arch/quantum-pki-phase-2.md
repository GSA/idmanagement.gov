---
layout: page
collection: arch
title: "PQC Phase 2 Quantum PKI"  
permalink: /quantum-pki/
pubdate: November 2026
division: Federal Identity and Cybersecurity Division

sidenav: arch
sticky_sidenav: true

subnav:
  - text: Summary
    href: '#summary'
  - text: How Phase 2 Builds on Phase 1
    href: '#how-phase-2-builds-on-phase-1'
  - text: Phase 2 Results and Agency Takeaways
    href: '#phase-2-results-and-agency-takeaways'
  - text: Technical Setup
    href: '#technical-setup'
  - text: Architecture
    href: '#architecture'
  - text: Remaining Gaps and Future Work
    href: '#remaining-gaps-and-future-work'
  - text: Contact Us
    href: '#contact-us'
---

## Summary

Federal agencies face an urgent and mandated timeline to transition away from quantum-vulnerable public-key cryptographic algorithms to quantum-attack-resistant algorithms. The National Institute of Standards and Technology (NIST) issued the first post-quantum cryptographic standards in August 2024, including FIPS 203, FIPS 204, and FIPS 205. National Security Memorandum 10 and Office of Management and Budget Memorandum M-23-02, Migrating to Post Quantum Cryptography, made PQC migration a federal requirement. More recently, Executive Order 14412 and OMB Memorandum M-26-15, Execution of the Migration to Post-Quantum Cryptography, further accelerated migration timelines. 

In 2026, the GSA Office of Government-wide Policy (OGP) conducted Phase 2 of its post-quantum cryptography experiment to demonstrate that agencies can begin preparing for this transition today. The experiment built and validated a post-quantum public key infrastructure, or PKI, environment for issuing and managing post-quantum certificates. This work included a post-quantum certificate authority, hardware-backed signing keys, certificate enrollment, credentialing, and post-quantum authentication use cases. Implementations aligned with FIPS 204 for the Module-Lattice-Based Digital Signature Algorithm, or ML-DSA, and FIPS 203 for the Module-Lattice-Based Key-Encapsulation Mechanism, or ML-KEM.

The experiment showed that a federal agency-style PKI environment can issue and use post-quantum certificates using commercially available technology. It also demonstrated a hybrid transition approach, where classical cryptography and post-quantum cryptography are used together to support migration while maintaining compatibility with existing systems.

## How Phase 2 Builds on Phase 1

Phase 1 of OGP’s experimentation identified several barriers to post-quantum PKI adoption, including software-based certificate authority keys, limited support for post-quantum authentication, reliance on a single certificate authority platform, and use of draft algorithm terminology.

Phase 2 focused on closing those gaps at the certificate authority service layer. The experiment introduced hardware-backed certificate authority signing keys, expanded testing across two certificate authority platforms, validated post-quantum VPN authentication and key exchange, and aligned implementation work with NIST post-quantum cryptographic standards.

## Phase 2 Results and Agency Takeaways

Phase 2 focused on building and testing post-quantum PKI capabilities in a managed lab. GSA built and validated a post-quantum certificate authority service layer using commercially available certificate authority software and hardware security modules. For agencies, this means post-quantum migration planning can move beyond inventories and strategy documents into lab builds, pilots, and operational testing.

The experiment validated hardware-backed ML-DSA-87 certificate authority signing, with certificate authority signing keys protected in a FIPS 140-3 Level 3 hardware security module. This is a foundational capability because downstream PKI use cases depend on trusted certificate authority signing keys that are protected and non-extractable. Agencies can begin testing the certificate authority layer now, even while some relying-party systems and end-user technologies continue to mature.

Phase 2 also validated non-human identity use cases as the most practical near-term starting point. The experiment demonstrated a post-quantum virtual private network using ML-DSA-87 for authentication and ML-KEM-768 for key exchange. It also demonstrated automated workload certificate issuance using the Automated Certificate Management Environment, or ACME, protocol. These use cases are more immediately actionable than PIV smart card authentication because they have fewer dependencies on smart card firmware, operating system middleware, and end-user device support.

The work further confirmed that agencies do not need to make a single high-risk cutover from classical to post-quantum cryptography. Hybrid certificates and parallel classical/post-quantum issuance can help agencies introduce post-quantum cryptography while maintaining compatibility with systems that do not yet support post-quantum algorithms. Consistent with [NIST IR 8547](https://csrc.nist.gov/pubs/ir/8547/final){:target="_blank"}{:rel="noopener noreferrer"}{:class="usa-link"}, these approaches should be treated as transition mechanisms rather than the final end state.

## Technical Setup

The experiment used commercial software and hardware similar to what federal agencies may use in their own environments. The implementation included: 

- **Certificate Authority Software**: EJBCA Enterprise 9.5.1 and Red Hat Certificate System 11.9.0.

- **Hardware Security**: Thales Luna Network Hardware Security Module 7, validated to FIPS 140-3 Level 3, for non-extractable certificate authority signing keys.

- **Standards Alignment**: Implementations aligned with FIPS 204 for Module-Lattice-Based Digital Signature Algorithm, or ML-DSA, and FIPS 203 for Module-Lattice-Based Key-Encapsulation Mechanism, or ML-KEM.

- **Enrollment Protocol**: The Automated Certificate Management Environment, or ACME, protocol was used to test automated workload certificate issuance. 

- **Hybrid Certificate Testing**: The experiment tested certificates that combine classical and post-quantum cryptography to support systems during the migration period. 

- **Algorithms Tested**: ML-DSA-87 was used for post-quantum digital signatures, and ML-KEM-768 was used for post-quantum key exchange in the VPN use case.

## Architecture

Figure 1 shows the Phase 2 architecture, including the certificate authority layer, hardware security module, enrollment interfaces, and validation services.

![Figure 1: Architecture diagram showing the process for requesting certificates and checking certificate status.]({{site.baseurl}}/assets/arch/quantum-pki/figure1_phase2_architecture.png)
**Figure 1:** Architecture diagram showing the process for requesting certificates and checking certificate status.

## Remaining Gaps and Future Work

Phase 2 identified areas that remain dependent on further technology maturation. Post-quantum certificate authority operations, automated workload certificates, certificate revocation list validation, and post-quantum VPN authentication are feasible today in a controlled environment. Full post-quantum PIV smart card authentication and post-quantum mutual TLS client authentication remain constrained by vendor, platform, middleware, operating system, and relying-party support. Future phases will build on this foundation through additional smart card testing, relying-party interoperability testing, post-quantum mutual TLS client authentication, and continued tracking of vendor support.

## Contact Us

A full findings report is available for federal agencies. Interested parties may contact us to request the Phase 2 findings report and a briefing at [icam@gsa.gov](mailto:icam@gsa.gov).



