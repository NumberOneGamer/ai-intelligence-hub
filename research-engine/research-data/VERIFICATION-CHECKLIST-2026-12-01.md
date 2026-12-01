# Human verification checklist (research refresh, 2026-12-01)

Status: every claim below is PROPOSED (or UNKNOWN). None is VERIFIED. Per the README only a human may verify, after opening the source.
Quotes were checked to be verbatim in the page text fetched 2026-12-01 (04:05 Cairo). Prices and limits change fast (V1 = 30 day expiry): open the link and confirm before verifying.
To verify: open the URL, find the quote, then `verify <CLAIM_ID> --reviewer human:<name> --i-opened-the-source`. Or tell Instinct, per tool: "I opened these sources, verify under human:<name>".
Note: research.db is local-only (gitignored); claims live in `research-data/tools/*.json`.

## ChatGPT (TL-0001) - RESEARCHING
Hold reason: awaiting human verification: every claim is PROPOSED or UNKNOWN; only a human can set VERIFIED (research-engine README); no claim yet for: key_features, open_source_status; vendor does not state or fetch failed (UNKNOWN): key_features, open_source_status, pricing_details

- **CLM-000001** `pricing_details.plans` [PROPOSED] The pricing page lists plans named Go, Plus and Pro, plus a Free plan in its feature table.
  - source: https://chatgpt.com/pricing (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - quote: "Best for advanced work and productivity"
  - quote: "Plan: Free, Feature: Regular quality & speed updates as models improve, Yes"
- **CLM-000002** `free_plan_available` [PROPOSED] The feature table has a Free plan column with entries marked Yes.
  - source: https://chatgpt.com/pricing (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - quote: "Plan: Free, Feature: Regular quality & speed updates as models improve, Yes"
- **CLM-000003** `pricing_details.amounts` [UNKNOWN] Price amounts are absent from the retrieved pricing page text; they were not stated in what was captured.
  - source: https://chatgpt.com/pricing (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - note: not stated in the captured page text
- **CLM-000005** `api_availability` [PROPOSED] An OpenAI API Platform sign-up landing page exists; endpoints, auth and pricing were not shown in the retrieved text.
  - source: https://platform.openai.com/docs/overview (OFFICIAL_DOCS, fetched 2026-11-30T20:52:00Z)
  - quote: "Build on the OpenAI API Platform"
- **CLM-000050** `privacy_notes` [PROPOSED] OpenAI's privacy policy says it may use Content you provide to train the models that power ChatGPT, with an opt-out.
  - source: https://openai.com/policies/privacy-policy/ (OFFICIAL_LEGAL, fetched 2026-12-01T02:05:00Z)
  - quote: "we may use Content you provide us to improve our Services, for example to train the models that power ChatGPT"
  - quote: "Read our instructions"
- **CLM-000051** `availability_status` [PROPOSED] The OpenAI Help Center says ChatGPT is free to use, with subscription plans on the pricing page.
  - source: https://help.openai.com/en/articles/6783457-what-is-chatgpt (OFFICIAL_DOCS, fetched 2026-12-01T02:05:00Z)
  - quote: "ChatGPT is free to use, though we do have subscription plans available on our pricing page."
- **CLM-000052** `key_features` [UNKNOWN] Official docs fetched do not give a current feature list (help article is dated and describes GPT-3.5; chatgpt.com/features is a login wall).
  - source: https://help.openai.com/en/articles/6783457-what-is-chatgpt (OFFICIAL_DOCS, fetched 2026-12-01T02:05:00Z)
  - note: not stated in fetched official docs
- **CLM-000053** `open_source_status` [UNKNOWN] The vendor legal page fetched does not state the product's open-source status.
  - source: https://openai.com/policies/privacy-policy/ (OFFICIAL_LEGAL, fetched 2026-12-01T02:05:00Z)
  - note: not stated; absence is not evidence

## Claude (TL-0002) - RESEARCHING
Hold reason: awaiting human verification: every claim is PROPOSED or UNKNOWN; only a human can set VERIFIED (research-engine README); no claim yet for: open_source_status; vendor does not state or fetch failed (UNKNOWN): open_source_status

- **CLM-000006** `pricing_details.free` [PROPOSED] A Free plan at $0 with limited usage every 5 hours and every week is listed.
  - source: https://claude.com/pricing (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - quote: "Try Claude $0 Free for everyone"
  - quote: "Limited usage every 5 hours and every week*"
- **CLM-000007** `free_plan_available` [PROPOSED] The pricing page lists a Free plan: 'Free for everyone'.
  - source: https://claude.com/pricing (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - quote: "Free for everyone"
- **CLM-000008** `pricing_details.pro` [PROPOSED] The Pro plan is listed at $17 per month with an annual subscription discount ($200 billed up front), $20 if billed monthly.
  - source: https://claude.com/pricing (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - quote: "For everyday work $17 Per month with annual subscription discount ($200 billed up front). $20 if billed monthly."
- **CLM-000009** `pricing_details.max` [PROPOSED] The Max plan is listed at $100 and the Ultra plan at $200 (billing period text not captured for these two).
  - source: https://claude.com/pricing (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - quote: "5x Pro usage every 5 hours and every week*"
  - quote: "$200 a month in API credits, up from $100 on Max"
- **CLM-000010** `api_availability` [PROPOSED] Docs describe the Claude API as a RESTful API at api.anthropic.com for sending messages to Claude models.
  - source: https://docs.claude.com/en/api/overview (OFFICIAL_DOCS, fetched 2026-11-30T20:52:00Z)
  - quote: "The Claude API is a RESTful API at `https://api.anthropic.com`"
- **CLM-000011** `privacy_notes` [PROPOSED] The privacy policy lists 'training our models' among purposes for using personal data; whether this covers user conversations by plan is not settled by this excerpt.
  - source: https://www.anthropic.com/legal/privacy (OFFICIAL_LEGAL, fetched 2026-11-30T20:52:00Z)
  - quote: "To improve the Services and conduct research, including training our models"
- **CLM-000054** `privacy_notes` [PROPOSED] Anthropic's privacy policy says Inputs and Outputs may be used to train models unless the user opts out in account settings, with exceptions for flagged or reported content.
  - source: https://www.anthropic.com/legal/privacy (OFFICIAL_LEGAL, fetched 2026-12-01T02:05:00Z)
  - quote: "We may use your Inputs and Outputs to train and improve Anthropic AI models, unless you opt out through your account settings."
- **CLM-000055** `key_features` [PROPOSED] Claude API docs list a Messages API for conversational use and a Message Batches API for asynchronous bulk requests.
  - source: https://docs.claude.com/en/api/overview (OFFICIAL_DOCS, fetched 2026-12-01T02:05:00Z)
  - quote: "Messages API: Send messages to Claude for conversational interactions"
  - quote: "Message Batches API: Process large volumes of Messages requests asynchronously"
- **CLM-000056** `availability_status` [PROPOSED] Anthropic docs point users to claude.ai for chat and describe building on Claude through the API.
  - source: https://docs.claude.com/en/docs/intro (OFFICIAL_DOCS, fetched 2026-12-01T02:05:00Z)
  - quote: "Looking to chat with Claude? Visit claude.ai."
  - quote: "Anthropic offers two ways to build with Claude"
- **CLM-000057** `open_source_status` [UNKNOWN] The vendor legal page fetched does not state the product's open-source status.
  - source: https://www.anthropic.com/legal/privacy (OFFICIAL_LEGAL, fetched 2026-12-01T02:05:00Z)
  - note: not stated; absence is not evidence

## ComfyUI (TL-0003) - RESEARCHING
Hold reason: awaiting human verification: every claim is PROPOSED or UNKNOWN; only a human can set VERIFIED (research-engine README)

- **CLM-000012** `licence_spdx` [PROPOSED] The repository licence file is the GNU General Public License version 3 (SPDX GPL-3.0; the exact -only/-or-later variant was not checked).
  - source: https://raw.githubusercontent.com/comfyanonymous/ComfyUI/master/LICENSE (OFFICIAL_LEGAL, fetched 2026-11-30T20:52:00Z)
  - quote: "GNU GENERAL PUBLIC LICENSE Version 3, 29 June 2007"
- **CLM-000013** `open_source_status` [PROPOSED] The licence file is GPL version 3, a copyleft open-source licence.
  - source: https://raw.githubusercontent.com/comfyanonymous/ComfyUI/master/LICENSE (OFFICIAL_LEGAL, fetched 2026-11-30T20:52:00Z)
  - quote: "GNU GENERAL PUBLIC LICENSE Version 3, 29 June 2007"
- **CLM-000014** `key_features` [PROPOSED] README: runs large open-source models on as low as 4GB VRAM and 8GB RAM (vendor claim, untested).
  - source: https://github.com/comfyanonymous/ComfyUI (OFFICIAL_DOCS, fetched 2026-11-30T20:52:00Z)
  - quote: "as low as 4GB vram + 8GB ram"
- **CLM-000015** `key_features` [PROPOSED] README: partner nodes provide access to closed-source models (may carry third-party costs; not researched).
  - source: https://github.com/comfyanonymous/ComfyUI (OFFICIAL_DOCS, fetched 2026-11-30T20:52:00Z)
  - quote: "Partner nodes provide access to the best closed source models"
- **CLM-000058** `pricing_details` [PROPOSED] Comfy Cloud pricing page lists a $0 tier with 5 free runs and a paid Standard plan; the local ComfyUI app is not priced on this page.
  - source: https://www.comfy.org/pricing (OFFICIAL_PRICING, fetched 2026-12-01T02:05:00Z)
  - quote: "$0"
  - quote: "5 free runs on Comfy Cloud Standard plan"
  - quote: "After your 5 free runs, you’ll need a paid plan to keep using Comfy Cloud."
- **CLM-000059** `free_plan_available` [PROPOSED] For Comfy Cloud, new users who sign up with Google or Github get 5 free runs; after that a paid plan is needed.
  - source: https://www.comfy.org/pricing (OFFICIAL_PRICING, fetched 2026-12-01T02:05:00Z)
  - quote: "For new users who sign up with Google or Github:"
  - quote: "5 free runs on Comfy Cloud Standard plan"
- **CLM-000060** `api_availability` [PROPOSED] ComfyUI docs describe Comfy Router, one API endpoint with a single key for partner models.
  - source: https://docs.comfy.org/ (OFFICIAL_DOCS, fetched 2026-12-01T02:05:00Z)
  - quote: "Call partner models through one API endpoint with a single key"
- **CLM-000061** `privacy_notes` [PROPOSED] Comfy's privacy page says it does not sell personal information. It does not address model training in the text fetched.
  - source: https://www.comfy.org/privacy (OFFICIAL_LEGAL, fetched 2026-12-01T02:05:00Z)
  - quote: "We do not sell personal information."
- **CLM-000062** `availability_status` [PROPOSED] ComfyUI docs offer installation on Windows, macOS and Linux.
  - source: https://docs.comfy.org/ (OFFICIAL_DOCS, fetched 2026-12-01T02:05:00Z)
  - quote: "Install ComfyUI on Windows, macOS, or Linux"

## Cursor (TL-0008) - RESEARCHING
Hold reason: awaiting human verification: every claim is PROPOSED or UNKNOWN; only a human can set VERIFIED (research-engine README); DISPUTED claims need resolution (official pages conflict or look inconsistent); no claim yet for: free_plan_available, key_features, api_availability, privacy_notes, availability_status, open_source_status

- **CLM-000033** `pricing_details.retrieved` [DISPUTED] As retrieved, cursor.com/pricing shows plans Free, Plus $8/month, Premium $30/month, Super $100/month, Ultra $200/month with Grok features.
  - source: https://cursor.com/pricing (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - quote: "$8/month"
  - quote: "Grok Chat, Voice, Imagine, and Build"
- **CLM-000034** `description` [DISPUTED] As retrieved, docs.cursor.com describes the Agents Window as the Grok Build desktop app.
  - source: https://docs.cursor.com/ (OFFICIAL_DOCS, fetched 2026-11-30T20:52:00Z)
  - quote: "The Agents Window is the Grok Build desktop app"

## ElevenLabs (TL-0006) - RESEARCHING
Hold reason: awaiting human verification: every claim is PROPOSED or UNKNOWN; only a human can set VERIFIED (research-engine README); no claim yet for: open_source_status; vendor does not state or fetch failed (UNKNOWN): open_source_status

- **CLM-000025** `free_plan_available` [PROPOSED] A Free plan at $0/mo is listed (Text to Speech, Speech to Text and other tools).
  - source: https://elevenlabs.io/pricing (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - quote: "### Free $0/mo"
- **CLM-000026** `pricing_details.paid` [PROPOSED] Page shows a Black Friday promotion: Starter $1 first month then $6 per month, Creator $22 per month, Pro $99/mo. Promotional pricing, so it can lapse.
  - source: https://elevenlabs.io/pricing (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - quote: "$1 first month Then $6 per month"
  - quote: "Then $22 per month"
  - quote: "$99/mo"
- **CLM-000027** `api_availability` [PROPOSED] Docs say the API can be used over HTTP or WebSocket with official Python and Node.js libraries.
  - source: https://elevenlabs.io/docs/api-reference/introduction (OFFICIAL_DOCS, fetched 2026-11-30T20:52:00Z)
  - quote: "You can interact with the API through HTTP or Websocket requests from any language"
- **CLM-000028** `commercial_use_notes` [PROPOSED] Terms of Use: free-of-charge users may only use the Services for non-commercial purposes.
  - source: https://elevenlabs.io/terms-of-use (OFFICIAL_LEGAL, fetched 2026-11-30T20:52:00Z)
  - quote: "you may only use the Services for non-commercial purposes"
- **CLM-000063** `privacy_notes` [PROPOSED] ElevenLabs privacy policy says it uses personal information to research, build, train and improve its AI models.
  - source: https://elevenlabs.io/privacy-policy (OFFICIAL_LEGAL, fetched 2026-12-01T02:05:00Z)
  - quote: "We use your personal information to research, build, train and improve our AI models."
- **CLM-000064** `key_features` [PROPOSED] ElevenLabs docs describe text-to-speech, speech-to-text, voice cloning, voice agents and generative audio.
  - source: https://elevenlabs.io/docs/overview/intro (OFFICIAL_DOCS, fetched 2026-12-01T02:05:00Z)
  - quote: "ElevenLabs provides AI voice infrastructure: text-to-speech, speech-to-text, voice cloning, voice agents, and generative audio."
- **CLM-000065** `availability_status` [PROPOSED] ElevenLabs pricing page lists a Free tier including Text to Speech, Speech to Text and Sound Effects (page carried a Black Friday banner when fetched).
  - source: https://elevenlabs.io/pricing (OFFICIAL_PRICING, fetched 2026-12-01T02:05:00Z)
  - quote: "### Free"
  - quote: "- Text to Speech"
- **CLM-000066** `open_source_status` [UNKNOWN] The vendor legal page fetched does not state the product's open-source status.
  - source: https://elevenlabs.io/privacy-policy (OFFICIAL_LEGAL, fetched 2026-12-01T02:05:00Z)
  - note: not stated; absence is not evidence

## Gamma (TL-0013) - RESEARCHING
Hold reason: awaiting human verification: every claim is PROPOSED or UNKNOWN; only a human can set VERIFIED (research-engine README); no claim yet for: open_source_status; vendor does not state or fetch failed (UNKNOWN): open_source_status

- **CLM-000047** `free_plan_available` [PROPOSED] A Free plan is listed ('Create up to 10 slides per prompt', no credit card required).
  - source: https://gamma.app/pricing (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - quote: "Create up to 10 slides per prompt"
  - quote: "No credit card required"
- **CLM-000048** `free_plan_limitations` [PROPOSED] Free: up to 10 slides per prompt. Plus: up to 100 slides per prompt and removes Gamma branding.
  - source: https://gamma.app/pricing (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - quote: "Create up to 10 slides per prompt"
  - quote: "Create up to 100 slides per prompt"
- **CLM-000067** `pricing_details` [PROPOSED] Gamma pricing page lists Free (400 credits at signup), Plus (1,500 monthly credits) and Pro (4,000 monthly credits), with Plus at $9 and Pro at $18 per month.
  - source: https://gamma.app/pricing (OFFICIAL_PRICING, fetched 2026-12-01T02:05:00Z)
  - quote: "400 credits at signup"
  - quote: "1,500 monthly credits"
  - quote: "4,000 monthly credits"
  - quote: "$9 USD / month"
  - quote: "$18 USD / month"
- **CLM-000068** `key_features` [PROPOSED] Gamma developer docs say its API and MCP can generate branded presentations, documents, webpages and social posts, then read, edit and export them.
  - source: https://developers.gamma.app/ (OFFICIAL_DOCS, fetched 2026-12-01T02:05:00Z)
  - quote: "generate branded presentations, documents, webpages, and social posts, then read, edit, and export them"
- **CLM-000069** `api_availability` [PROPOSED] Gamma docs say API keys are available on all plans including Free, usage limited by credits and plan limits.
  - source: https://developers.gamma.app/ (OFFICIAL_DOCS, fetched 2026-12-01T02:05:00Z)
  - quote: "API keys are available on all plans, including Free; usage is limited by your credits and your plan's limits"
- **CLM-000070** `privacy_notes` [PROPOSED] Gamma's privacy policy says personal information may be used to train its AI models.
  - source: https://gamma.app/privacy (OFFICIAL_LEGAL, fetched 2026-12-01T02:05:00Z)
  - quote: "to train our artificial intelligence models"
- **CLM-000071** `availability_status` [PROPOSED] Gamma pricing page offers a Free plan with signup credits.
  - source: https://gamma.app/pricing (OFFICIAL_PRICING, fetched 2026-12-01T02:05:00Z)
  - quote: "Free includes:"
  - quote: "400 credits at signup"
- **CLM-000072** `open_source_status` [UNKNOWN] The vendor legal page fetched does not state the product's open-source status.
  - source: https://gamma.app/privacy (OFFICIAL_LEGAL, fetched 2026-12-01T02:05:00Z)
  - note: not stated; absence is not evidence

## Leonardo.Ai (TL-0004) - RESEARCHING
Hold reason: awaiting human verification: every claim is PROPOSED or UNKNOWN; only a human can set VERIFIED (research-engine README); no claim yet for: open_source_status; vendor does not state or fetch failed (UNKNOWN): open_source_status

- **CLM-000016** `pricing_details.free` [PROPOSED] A FREE plan at $0 per month with 150 fast tokens per day is listed (prices shown excluding tax).
  - source: https://leonardo.ai/pricing (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - quote: "$0 /month"
  - quote: "Fast Tokens150 / day"
- **CLM-000017** `free_plan_available` [PROPOSED] The pricing page lists a FREE plan.
  - source: https://leonardo.ai/pricing (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - quote: "Perfect for casual creators who want to explore AI art"
- **CLM-000018** `pricing_details.paid` [PROPOSED] Essential $12, Premium $30 and Ultimate $60 per month are listed, ex. tax.
  - source: https://leonardo.ai/pricing (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - quote: "$12 /month"
  - quote: "$30 /month"
  - quote: "$60 /month"
- **CLM-000019** `free_plan_limitations` [PROPOSED] FREE plan: creations are public, model access is Auto only, 1 personal collection.
  - source: https://leonardo.ai/pricing (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - quote: "Model AccessAuto Only"
  - quote: "Creations accessPublic"
- **CLM-000020** `api_availability` [PROPOSED] Docs say API access is separate from free or web app subscriptions and needs purchased API credits.
  - source: https://docs.leonardo.ai/ (OFFICIAL_DOCS, fetched 2026-11-30T20:52:00Z)
  - quote: "API access is separate from free or web app subscriptions."
- **CLM-000073** `key_features` [PROPOSED] Leonardo docs have guides for music, sound effects and dialogue generation via the REST API (docs also cover image generation).
  - source: https://docs.leonardo.ai/ (OFFICIAL_DOCS, fetched 2026-12-01T02:05:00Z)
  - quote: "This guide shows how to generate music using the Music v1 model via the Leonardo.AI REST API."
  - quote: "This guide shows how to generate spoken dialogue using the Dialogue v3 model via the Leonardo.AI REST API."
- **CLM-000074** `privacy_notes` [PROPOSED] Leonardo's privacy policy says it may analyse user Content to train its algorithms and models, with an opt-out described on the page.
  - source: https://leonardo.ai/privacy-policy (OFFICIAL_LEGAL, fetched 2026-12-01T02:05:00Z)
  - quote: "We may analyse your Content and related data in your account to improve the Service, and to train our algorithms, models, and AI products and services using machine learning"
- **CLM-000075** `availability_status` [PROPOSED] Leonardo pricing page lists a FREE plan at $0 per month with a daily token allowance.
  - source: https://leonardo.ai/pricing (OFFICIAL_PRICING, fetched 2026-12-01T02:05:00Z)
  - quote: "### FREE"
  - quote: "$0 /month"
  - quote: "Fast Tokens150 / day"
- **CLM-000076** `open_source_status` [UNKNOWN] The vendor legal page fetched does not state the product's open-source status.
  - source: https://leonardo.ai/privacy-policy (OFFICIAL_LEGAL, fetched 2026-12-01T02:05:00Z)
  - note: not stated; absence is not evidence

## n8n (TL-0010) - RESEARCHING
Hold reason: awaiting human verification: every claim is PROPOSED or UNKNOWN; only a human can set VERIFIED (research-engine README)

- **CLM-000038** `pricing_details.paid` [PROPOSED] Hosted plans: Starter 20 EUR/mo and Pro 50 EUR/mo billed annually, Business 667 EUR/mo billed annually, Enterprise contact sales.
  - source: https://n8n.io/pricing/ (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - quote: "20€/mo, billed annually"
  - quote: "50€/mo, billed annually"
  - quote: "667€/mo, billed annually"
- **CLM-000039** `free_plan_available` [PROPOSED] A self-hosted Community Edition is available on GitHub; no free hosted plan is listed on the pricing page.
  - source: https://n8n.io/pricing/ (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - quote: "A standard, self-hosted version of n8n is available on GitHub."
- **CLM-000040** `open_source_status` [PROPOSED] LICENSE.md uses the Sustainable Use License for most of the code and a separate Enterprise licence for .ee files. This is source-available, not an OSI open-source licence.
  - source: https://raw.githubusercontent.com/n8n-io/n8n/master/LICENSE.md (OFFICIAL_LEGAL, fetched 2026-11-30T20:52:00Z)
  - quote: "the Sustainable Use License"
- **CLM-000077** `key_features` [PROPOSED] n8n docs describe it as a fair-code licensed workflow automation tool combining AI features with business process automation.
  - source: https://docs.n8n.io/ (OFFICIAL_DOCS, fetched 2026-12-01T02:05:00Z)
  - quote: "n8n is a fair-code licensed workflow automation tool that combines AI features with business process automation."
- **CLM-000078** `api_availability` [PROPOSED] n8n docs say a public REST API is available on Cloud Starter, Pro and Enterprise and all self-hosted editions, not on the free trial.
  - source: https://docs.n8n.io/api/ (OFFICIAL_DOCS, fetched 2026-12-01T02:05:00Z)
  - quote: "Use n8n's public REST API to perform tasks programmatically instead of through the GUI."
  - quote: "Self-hosted: All editions"
  - quote: "It isn't available on the free trial."
- **CLM-000079** `privacy_notes` [PROPOSED] n8n's privacy notice says personal data processed through its website or services is not used to train n8n or third-party ML models.
  - source: https://n8n.io/legal/privacy (OFFICIAL_LEGAL, fetched 2026-12-01T02:05:00Z)
  - quote: "We do not use personal data processed in connection with the Website or Services, including data from third-party services or integrations, to train n8n or third party machine learning (ML) models."
- **CLM-000080** `availability_status` [PROPOSED] n8n docs list Cloud plans Starter, Pro and Enterprise and self-hosted editions.
  - source: https://docs.n8n.io/api/ (OFFICIAL_DOCS, fetched 2026-12-01T02:05:00Z)
  - quote: "n8n Cloud: Starter, Pro, Enterprise"

## Notion (TL-0012) - RESEARCHING
Hold reason: awaiting human verification: every claim is PROPOSED or UNKNOWN; only a human can set VERIFIED (research-engine README); no claim yet for: privacy_notes, open_source_status; vendor does not state or fetch failed (UNKNOWN): open_source_status, privacy_notes

- **CLM-000044** `pricing_details.plans` [PROPOSED] Free $0, Plus $10, Business $20 per seat per month; Enterprise custom pricing. Plus includes a trial of Notion AI.
  - source: https://www.notion.com/pricing (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - quote: "$0 per seat / month"
  - quote: "$10 per seat / month"
  - quote: "$20 per seat / month"
  - quote: "Trial of Notion AI"
- **CLM-000045** `free_plan_available` [PROPOSED] A Free plan at $0 per seat per month is listed for individuals.
  - source: https://www.notion.com/pricing (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - quote: "$0 per seat / month For individuals to organize personal projects and life."
- **CLM-000046** `api_availability` [PROPOSED] Developer docs show how to create a page with a personal access token and a single API request.
  - source: https://developers.notion.com/ (OFFICIAL_DOCS, fetched 2026-11-30T20:52:00Z)
  - quote: "Create a page in your Notion workspace with a personal access token and a single API request."
- **CLM-000081** `key_features` [PROPOSED] Notion developer docs describe building tools and automations that create pages, organize data and share feedback in Notion.
  - source: https://developers.notion.com/ (OFFICIAL_DOCS, fetched 2026-12-01T02:05:00Z)
  - quote: "Build tools and automations that create pages, organize data, and share feedback in Notion."
- **CLM-000082** `availability_status` [PROPOSED] Notion pricing page lists a Free plan at $0 per seat per month.
  - source: https://www.notion.com/pricing (OFFICIAL_PRICING, fetched 2026-12-01T02:05:00Z)
  - quote: "### Free"
  - quote: "$0 per seat / month"
- **CLM-000083** `privacy_notes` [UNKNOWN] Notion privacy page fetched does not state whether user content is used for model training.
  - source: https://www.notion.com/help/privacy (OFFICIAL_LEGAL, fetched 2026-12-01T02:05:00Z)
  - note: not stated in fetched page
- **CLM-000084** `open_source_status` [UNKNOWN] The vendor legal page fetched does not state the product's open-source status.
  - source: https://www.notion.com/help/privacy (OFFICIAL_LEGAL, fetched 2026-12-01T02:05:00Z)
  - note: not stated; absence is not evidence

## OpenAI Whisper (TL-0007) - RESEARCHING
Hold reason: awaiting human verification: every claim is PROPOSED or UNKNOWN; only a human can set VERIFIED (research-engine README); no claim yet for: pricing_details, free_plan_available, privacy_notes; vendor does not state or fetch failed (UNKNOWN): free_plan_available, pricing_details, privacy_notes

- **CLM-000029** `licence_spdx` [PROPOSED] The LICENSE file is titled MIT License, copyright 2022 OpenAI.
  - source: https://raw.githubusercontent.com/openai/whisper/main/LICENSE (OFFICIAL_LEGAL, fetched 2026-11-30T20:52:00Z)
  - quote: "MIT License Copyright (c) 2022 OpenAI"
- **CLM-000030** `key_features` [PROPOSED] README: code and model weights are released under the MIT License (weights are covered too).
  - source: https://github.com/openai/whisper (OFFICIAL_DOCS, fetched 2026-11-30T20:52:00Z)
  - quote: "Whisper's code and model weights are released under the MIT License."
- **CLM-000031** `open_source_status` [PROPOSED] The LICENSE file is the MIT License.
  - source: https://raw.githubusercontent.com/openai/whisper/main/LICENSE (OFFICIAL_LEGAL, fetched 2026-11-30T20:52:00Z)
  - quote: "Permission is hereby granted, free of charge, to any person obtaining a copy"
- **CLM-000032** `commercial_use_notes` [PROPOSED] MIT grants rights to use, modify, distribute and sell copies of the software; this covers the software, not legal advice.
  - source: https://raw.githubusercontent.com/openai/whisper/main/LICENSE (OFFICIAL_LEGAL, fetched 2026-11-30T20:52:00Z)
  - quote: "to use, copy, modify, merge, publish, distribute, sublicense, and/or sell"
- **CLM-000085** `pricing_details` [UNKNOWN] Whisper is a self-hosted model with no pricing page; hosted API pricing was not collected.
  - source: https://github.com/openai/whisper (OFFICIAL_DOCS, fetched 2026-12-01T02:05:00Z)
  - note: no official pricing source for the open model
- **CLM-000086** `free_plan_available` [UNKNOWN] No pricing page applies to the open model; free-plan concept not applicable and not stated.
  - source: https://github.com/openai/whisper (OFFICIAL_DOCS, fetched 2026-12-01T02:05:00Z)
  - note: not applicable/not stated
- **CLM-000087** `api_availability` [PROPOSED] OpenAI's speech-to-text guide lists the whisper-1 model among models for the hosted transcriptions endpoint.
  - source: https://platform.openai.com/docs/guides/speech-to-text (OFFICIAL_DOCS, fetched 2026-12-01T02:05:00Z)
  - quote: "`whisper-1`, `gpt-4o-transcribe`, `gpt-4o-mini-transcribe`,"
  - quote: "https://api.openai.com/v1/audio/transcriptions"
- **CLM-000088** `privacy_notes` [UNKNOWN] Whisper (self-hosted) has no vendor privacy statement of its own; the OpenAI privacy policy covers OpenAI services, not local use. Not stated.
  - source: https://openai.com/policies/privacy-policy/ (OFFICIAL_LEGAL, fetched 2026-12-01T02:05:00Z)
  - note: not stated for self-hosted use
- **CLM-000089** `availability_status` [PROPOSED] The Whisper GitHub repository is available with a MIT License entry.
  - source: https://github.com/openai/whisper (OFFICIAL_DOCS, fetched 2026-12-01T02:05:00Z)
  - quote: "License: MIT License"

## Perplexity (TL-0009) - RESEARCHING
Hold reason: awaiting human verification: every claim is PROPOSED or UNKNOWN; only a human can set VERIFIED (research-engine README); no claim yet for: free_plan_available, privacy_notes, open_source_status; vendor does not state or fetch failed (UNKNOWN): free_plan_available, open_source_status, privacy_notes

- **CLM-000035** `pricing_details.top_tier` [PROPOSED] A higher tier is listed at US$167 per month billed annually; its plan name was not captured, and the Pro price was not captured.
  - source: https://www.perplexity.ai/pro (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - quote: "US$167 /month when billed annually"
- **CLM-000036** `free_plan_available` [UNKNOWN] The retrieved page does not state whether a free plan exists.
  - source: https://www.perplexity.ai/pro (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - note: not stated in the captured page text
- **CLM-000037** `api_availability` [PROPOSED] Docs describe an API platform with several APIs for research and Q&A.
  - source: https://docs.perplexity.ai/ (OFFICIAL_DOCS, fetched 2026-11-30T20:52:00Z)
  - quote: "The Perplexity API Platform is seven APIs that"
- **CLM-000090** `free_plan_available` [UNKNOWN] The Perplexity Pro page fetched (served in Spanish) does not clearly state whether a free plan exists; existing UNKNOWN stands.
  - source: https://www.perplexity.ai/pro (OFFICIAL_PRICING, fetched 2026-12-01T02:05:00Z)
  - note: not stated clearly in fetched page
- **CLM-000091** `key_features` [PROPOSED] Perplexity API docs describe a platform of seven APIs sharing one API key and host.
  - source: https://docs.perplexity.ai/ (OFFICIAL_DOCS, fetched 2026-12-01T02:05:00Z)
  - quote: "The Perplexity API Platform is seven APIs that share one API key and one host"
- **CLM-000092** `privacy_notes` [UNKNOWN] Perplexity's privacy policy page could not be fetched (empty result); the Terms of Service only refer to it. Training use not confirmed.
  - source: https://www.perplexity.ai/hub/legal/terms-of-service (OFFICIAL_LEGAL, fetched 2026-12-01T02:05:00Z)
  - note: privacy policy page not retrievable
- **CLM-000093** `availability_status` [PROPOSED] Perplexity Pro page lists a paid plan billed annually (page served in Spanish).
  - source: https://www.perplexity.ai/pro (OFFICIAL_PRICING, fetched 2026-12-01T02:05:00Z)
  - quote: "Elige tu plan"
- **CLM-000094** `open_source_status` [UNKNOWN] The vendor legal page fetched does not state the product's open-source status.
  - source: https://www.perplexity.ai/hub/legal/terms-of-service (OFFICIAL_LEGAL, fetched 2026-12-01T02:05:00Z)
  - note: not stated; absence is not evidence

## Runway (TL-0005) - RESEARCHING
Hold reason: awaiting human verification: every claim is PROPOSED or UNKNOWN; only a human can set VERIFIED (research-engine README); no claim yet for: open_source_status; vendor does not state or fetch failed (UNKNOWN): open_source_status

- **CLM-000021** `free_plan_available` [PROPOSED] A Free plan is listed: 'Free forever', with 125 credits (one time).
  - source: https://runwayml.com/pricing (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - quote: "Free forever. For people looking to explore Runway's AI Tools"
  - quote: "Includes 125 credits (one time)"
- **CLM-000022** `pricing_details.paid` [PROPOSED] Standard is shown at $12 ($8.40/month on the yearly toggle), Pro at $28 ($19.60), Max at $76 ($53.20); Standard includes 625 credits/month.
  - source: https://runwayml.com/pricing (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - quote: "$12 $8.40 /month"
  - quote: "$28 $19.60 /month"
  - quote: "$76 $53.20 /month"
  - quote: "625 credits/mo"
- **CLM-000023** `free_plan_limitations` [PROPOSED] Free plan credits are a one-time 125 credits with 5GB asset storage.
  - source: https://runwayml.com/pricing (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - quote: "Includes 125 credits (one time)"
  - quote: "5GB asset storage"
- **CLM-000024** `api_availability` [PROPOSED] Runway Dev lets developers use video, image and audio models through one API.
  - source: https://docs.dev.runwayml.com/ (OFFICIAL_DOCS, fetched 2026-11-30T20:52:00Z)
  - quote: "through one API"
- **CLM-000095** `key_features` [PROPOSED] Runway Dev docs say it brings video, image and audio models from Runway and other labs into apps through one API.
  - source: https://docs.dev.runwayml.com/ (OFFICIAL_DOCS, fetched 2026-12-01T02:05:00Z)
  - quote: "Runway Dev lets you bring video, image and audio models from Runway and other labs, including Kling, Seedance and GPT Image, directly into your apps, products, platforms and websites through one API."
- **CLM-000096** `privacy_notes` [PROPOSED] Runway's privacy policy says information may be used to improve the Service and conduct research. Model-training use is not stated in the text fetched.
  - source: https://runwayml.com/privacy-policy (OFFICIAL_LEGAL, fetched 2026-12-01T02:05:00Z)
  - quote: "Service improvement, research, and analytics."
- **CLM-000097** `availability_status` [PROPOSED] Runway pricing page lists a Free plan at $0 per month with 125 one-time credits.
  - source: https://runwayml.com/pricing (OFFICIAL_PRICING, fetched 2026-12-01T02:05:00Z)
  - quote: "Free forever. For people looking to explore Runway's AI Tools"
  - quote: "$0 /month"
  - quote: "Includes 125 credits (one time)"
- **CLM-000098** `open_source_status` [UNKNOWN] The vendor legal page fetched does not state open-source status for Runway's main product (Runway Robotics model is a separate product).
  - source: https://runwayml.com/privacy-policy (OFFICIAL_LEGAL, fetched 2026-12-01T02:05:00Z)
  - note: not stated for the main product

## Zapier (TL-0011) - RESEARCHING
Hold reason: awaiting human verification: every claim is PROPOSED or UNKNOWN; only a human can set VERIFIED (research-engine README); no claim yet for: pricing_details, open_source_status; vendor does not state or fetch failed (UNKNOWN): open_source_status, pricing_details

- **CLM-000041** `free_plan_available` [PROPOSED] The plan comparison table has Free, Professional, Team and Enterprise columns (a Free plan exists; limits and prices were not captured).
  - source: https://zapier.com/pricing (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - quote: "| Collaboration tools | Free | Professional | Team | Enterprise |"
- **CLM-000042** `pricing_details.amounts` [UNKNOWN] Price amounts are absent from the retrieved pricing page text (task-tier selector is client-side).
  - source: https://zapier.com/pricing (OFFICIAL_PRICING, fetched 2026-11-30T20:52:00Z)
  - note: not stated in the captured page text
- **CLM-000043** `api_availability` [PROPOSED] Developer docs cover MCP, SDK, integrations and embedding.
  - source: https://docs.zapier.com/ (OFFICIAL_DOCS, fetched 2026-11-30T20:52:00Z)
  - quote: "Documentation for Zapier's developer platform."
- **CLM-000099** `pricing_details` [UNKNOWN] Zapier pricing text fetched did not expose plan prices in extractable text; existing UNKNOWN stands.
  - source: https://zapier.com/pricing (OFFICIAL_PRICING, fetched 2026-12-01T02:05:00Z)
  - note: prices not in fetched text
- **CLM-000100** `key_features` [PROPOSED] Zapier docs say Zapier MCP gives MCP clients governed access to apps and actions.
  - source: https://docs.zapier.com/ (OFFICIAL_DOCS, fetched 2026-12-01T02:05:00Z)
  - quote: "Zapier MCP: One MCP server gives Claude, ChatGPT, Gemini, and any MCP client governed access to your apps and actions."
- **CLM-000101** `privacy_notes` [PROPOSED] Zapier's privacy policy says information is used for analytics and product development; model-training use is not stated in the text fetched.
  - source: https://zapier.com/privacy (OFFICIAL_LEGAL, fetched 2026-12-01T02:05:00Z)
  - quote: "Analytics and Product Development, including to analyze usage trends and preferences in order to improve our Sites and Services"
- **CLM-000102** `availability_status` [PROPOSED] Zapier pricing page says new accounts are enrolled in a free 14-day trial of the Professional plan.
  - source: https://zapier.com/pricing (OFFICIAL_PRICING, fetched 2026-12-01T02:05:00Z)
  - quote: "Yes! When you create a new Zapier account, you're instantly enrolled in a free 14-day trial of the Zapier Professional plan."
- **CLM-000103** `open_source_status` [UNKNOWN] The vendor legal page fetched does not state the product's open-source status.
  - source: https://zapier.com/privacy (OFFICIAL_LEGAL, fetched 2026-12-01T02:05:00Z)
  - note: not stated; absence is not evidence
