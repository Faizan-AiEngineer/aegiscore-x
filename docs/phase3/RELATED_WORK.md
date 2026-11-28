# Related work comparison

| Approach | Mechanism and threat model | Evaluation or evidence | Strength / likely overlap | Limitation or distinction for this study |
|---|---|---|---|---|
| NIST SP 800-207 | Resource-centered zero trust across network locations | Architectural standard | Identity and per-resource enforcement | AegisCore adds a tested transaction and evidence policy under local assumptions |
| [Macaroons](https://theory.stanford.edu/~ataly/Papers/macaroons.pdf) | Caveated bearer capabilities | Protocol and prototype | Attenuation and delegated authorization | Our rights checks include live shared reservation accounting |
| [CaMeL](https://arxiv.org/abs/2503.18813) | Capability and information-flow separation for untrusted tool data | Agent-task security benchmarks | Separates data from authority | Direct effect bounds here complement data-flow guarantees |
| [Can CaMeLs Talk?](https://arxiv.org/abs/2610.05640) | Multi-agent indirect instruction exposure | Author study and abstract | Strong overlap in multi-agent threat family | This work measures scoped typed effects and cumulative transaction caps |
| [AgentSpec](https://arxiv.org/abs/2503.18666) | Runtime action rules for LLM agents | Tested safety-rule cases | Enforcement around generated actions | Explicit durable witnessed reservation and recovery protocol |
| [AgentDojo](https://arxiv.org/abs/2406.13352) | Controlled tool-using tasks and security evaluation | Scenario benchmark | Separates task utility from policy failures | This work traces both committed effects and evidence obligations across outages |
| [RFC 9162](https://www.rfc-editor.org/rfc/rfc9162) | Public log consistency and inclusion | RFC protocol | Cryptographic witness and consistency concepts | The local log is neither public Certificate Transparency nor immutable storage |
| [Amazon Bedrock AgentCore Policy](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/policy.html) | Managed gateway policy enforcement | Official product documentation | Independent Cedar-based decisions | No empirical vendor comparison was performed |

The evidence supports a reproducible systems evaluation. It does not establish that the architecture is novel in isolation.
