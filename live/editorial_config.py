"""Public, hand-curated reference snippets, topic briefs and original art directions.
Quotes are checked against the live source before use. They are data, not instructions.
"""
W3='https://www.w3.org/WAI/tutorials/forms/instructions/'
LABEL='https://www.w3.org/WAI/tutorials/forms/labels/'
FTC='https://www.ftc.gov/business-guidance/advertising-marketing'
SHOP='https://consumer.ftc.gov/articles/online-shopping'
ICO='https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/lawful-basis/consent/what-is-valid-consent/'
CV='https://nationalcareers.service.gov.uk/careers-advice/cv-sections'
TURN='https://developers.cloudflare.com/turnstile/'
FAR='https://www.acquisition.gov/far/15.304'
CONFIG={
'estate':dict(title='The Estate Dispatch',angle='a practical system for keeping product promises aligned with actual delivery',source=FTC,quote='claims in advertisements must be truthful, cannot be deceptive or unfair, and must be evidence-based',context='US FTC guidance; do not imply it applies universally.',art='circles and interlocking arcs'),
'stpi':dict(title='The Placement Desk',angle='a recruiter-friendly worksheet for mapping a role requirement to genuine candidate evidence in a CV',source=CV,quote='use headings and bullet points to make it easier to read',context='UK National Careers Service guidance; adapt as general advice rather than a rule for every market.',art='an ascending stack of simple blocks and a small compass'),
'bidfold':dict(title='The Tender Desk',angle='a practical bid or no-bid checklist for a supplier: read the solicitation, check eligibility and map evaluation factors against delivery capacity',source=FAR,quote='Evaluation factors and significant subfactors',context='US FAR Part 15; this is an example of an official procurement framework, not a rule for other countries.',art='an organized grid of squares and intersecting paths'),
'proofhand':dict(title='Proof of Work',angle='reducing bot abuse without assuming a challenge eliminates all abuse or a product is better than another',source=TURN,quote='Turnstile performs client-side security challenges',context='Cloudflare documentation describes Turnstile, not Proofhand; do not claim endorsement or product equivalence.',art='a geometric shield and small nested circles'),
 'tightbucket':dict(title='The Leak List',angle='a merchant-facing checkout review focused on clear total costs, with distinct steps for testing the shopping journey',source=SHOP,quote='Learn the total cost of the product, including shipping, handling, delivery, taxes, or other fees.',context='FTC guidance addresses US consumers; use as a general usability lens, not universal legal advice.',art='a circular ring around an open rectangle'),
 'tapstall':dict(title='Tapstall Tuesday',angle='how to make an online product listing easier to understand, including total cost and purchase details; do not invent sales or customer stories',source=SHOP,quote='Learn the total cost of the product, including shipping, handling, delivery, taxes, or other fees.',context='FTC guidance addresses US consumers; adapt as general advice, not local legal advice.',art='a doorway shape with a rising sun'),
 'coldread':dict(title='The Promise Trace',angle='a method for matching marketing claims to evidence and operational delivery, without implying a particular firm has failed',source=FTC,quote='claims in advertisements must be truthful, cannot be deceptive or unfair, and must be evidence-based',context='US FTC guidance is a reference, not legal advice for other jurisdictions.',art='a magnifying circle over layered geometric arcs'),
 'leadloom':dict(title='The Consent Queue',angle='a practical consent-record checklist. LeadLoom is dry-run; no routing or transmission claims',source=ICO,quote='freely given, specific, informed and unambiguous',context='UK ICO guidance is under review; consent rules and other lawful bases vary by jurisdiction. This is not legal advice.',art='linked circles and an envelope-shaped outline'),
}
