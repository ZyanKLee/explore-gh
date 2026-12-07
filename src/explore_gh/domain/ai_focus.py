"""AI as the topic: does a repo exist for the use of AI? Then it goes to the AI section.

See docs/bewertung.md, "Sektion".
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass

from explore_gh.domain.model import Section, Signal, Snapshot
from explore_gh.domain.text import TermList, quoted

AI_TERMS = TermList(
    [
        "ai",
        "llm",
        "gpt",
        "chatgpt",
        "openai",
        "anthropic",
        "claude",
        "deepseek",
        "copilot",
        "codex",
        "ollama",
        "llama",
        "llamaindex",
        "vllm",
        "litellm",
        "gguf",
        "vlm",
        "language model",
        "foundation model",
        "huggingface",
        "hugging face",
        "diffusers",
        "openrouter",
        "lm studio",
        "open webui",
        "gemma",
        "mistral",
        "qwen",
        "sdxl",
        "aigc",
        "langchain",
        "langgraph",
        "crewai",
        "autogen",
        "tool calling",
        "text generation",
        "mcp",
        "rag",
        "agentic",
        "agent",
        "ai agent",
        "coding agent",
        "agent skill",
        "subagent",
        "multi agent",
        "chatbot",
        "genai",
        "generative ai",
        "large language model",
        "prompt engineering",
        "system prompt",
        "vibe coding",
        "stable diffusion",
        "diffusion model",
        "comfyui",
        "midjourney",
        "text to image",
        "image generation",
        "text to video",
        "video generation",
        "text to music",
        "music generation",
        "text to speech",
        "tts",
        "speech synthesis",
        "voice cloning",
        "voice clone",
        "mixture of experts",
    ],
    # "agent" has older meanings that have nothing to do with AI
    unless_in=[
        "user agent",
        "build agent",
        "ssh agent",
        "gpg agent",
        "tpm agent",
        "monitoring agent",
        "agent based",
    ],
)
MIN_PLACES = 2
MIN_README_MENTIONS = 5
# Topics are the owner's own labels: several different AI terms there decide on their own.
MIN_TOPIC_TERMS = 2
# A repo without description and topics has only name and README left to show its purpose.
MIN_README_MENTIONS_ALONE = 10
# A README that talks about little else than AI decides on its own, whatever the rest says.
MIN_README_MENTIONS_DOMINANT = 40
# Models and generators are never a side feature: they count anywhere in the description.
CORE_TERMS = TermList(
    [
        "llm",
        "large language model",
        "language model",
        "foundation model",
        "vlm",
        "gpt",
        "chatgpt",
        "chatbot",
        "text generation",
        "generative ai",
        "genai",
        "aigc",
        "text to image",
        "image generation",
        "text to video",
        "video generation",
        "text to music",
        "music generation",
        "text to speech",
        "tts",
        "speech synthesis",
        "voice cloning",
        "voice clone",
        "stable diffusion",
        "diffusion model",
        "sdxl",
        "comfyui",
        "midjourney",
        "mixture of experts",
        "gguf",
        "llama",
        "qwen",
        "gemma",
        "mistral",
        "deepseek",
        "vllm",
        "ollama",
        "huggingface",
        "hugging face",
        "diffusers",
    ]
)
# Other AI terms count in the description only in its head, before the product gets its
# extras: "Self-hosted mail hub ... ready for AI agents via MCP" is a mail hub.
SIDE_FEATURE_START = re.compile(
    r"\s(?:with|via|plus|that|including|featuring|and an?)\s|[:;—–(]|\s-\s|\.\s",
    re.IGNORECASE,
)
# A name of one or two words before a colon or dash is no head: "Chief: a workspace for AI
# agents". Three words are mostly the product already: "Self-hosted mail hub: …".
NAME_LEAD = re.compile(r"^\s*[^\s:—–]+(?:\s+[^\s:—–]+)?\s*(?::|—|–|\s-\s)\s*")
# Among the topics, "mcp" alone marks a tool that offers an MCP server on the side.
SIDE_FEATURE_TOPICS = frozenset({"mcp"})
# Words that say nothing about a repo's purpose: "The official code of ToolSpace".
FILLER_WORDS = frozenset(
    "a an the this is of for to and official code repo repository implementation "
    "source project application app demo paper".split()
)


@dataclass(frozen=True)
class AiFocus:
    section: Section
    signals: tuple[Signal, ...]  # one per place that names AI terms, all with weight 0


class AiFocusClassifier:
    def classify(self, snapshot: Snapshot) -> AiFocus:
        return self.classify_text(
            name=snapshot.repo.name,
            description=snapshot.description,
            topics=snapshot.topics,
            readme=snapshot.readme,
        )

    def classify_text(
        self, *, name: str, description: str, topics: Sequence[str], readme: str
    ) -> AiFocus:
        """The same rule for repos without a Snapshot, such as HN and Lobsters projects."""
        signals = []
        places = 0  # places that name AI as the purpose, not as a side feature

        found = AI_TERMS.distinct(" . ".join(topics))
        topic_terms = [term for term in found if term not in SIDE_FEATURE_TOPICS]
        if topic_terms:
            signals.append(_signal(f"Topics: AI-Begriffe {quoted(found)}"))
            places += 1
        elif found:
            signals.append(_signal(f"Topics (Nebenfunktion): AI-Begriffe {quoted(found)}"))

        if found := AI_TERMS.distinct(name):
            signals.append(_signal(f"Name: AI-Begriffe {quoted(found)}"))
            places += 1

        if found := AI_TERMS.distinct(description):
            if AI_TERMS.distinct(_head(description)) or CORE_TERMS.distinct(description):
                signals.append(_signal(f"Beschreibung: AI-Begriffe {quoted(found)}"))
                places += 1
            else:
                signals.append(
                    _signal(f"Beschreibung (Nebenfunktion): AI-Begriffe {quoted(found)}")
                )

        mentions = AI_TERMS.find(readme)
        if len(mentions) >= MIN_README_MENTIONS:
            terms = quoted(dict.fromkeys(mentions))
            signals.append(_signal(f"README: {len(mentions)}-mal AI-Begriffe ({terms})"))
            places += 1

        bare = _says_nothing(description, name) and not topics
        focused = (
            places >= MIN_PLACES
            or len(topic_terms) >= MIN_TOPIC_TERMS
            or len(mentions) >= MIN_README_MENTIONS_DOMINANT
            or (bare and len(mentions) >= MIN_README_MENTIONS_ALONE)
        )
        return AiFocus(section=Section.AI if focused else Section.MAIN, signals=tuple(signals))


def _head(description: str) -> str:
    """What the description says the repo is, before its extras."""
    lead = NAME_LEAD.match(description)
    rest = description[lead.end() :] if lead else description
    cut = SIDE_FEATURE_START.search(rest)
    return rest[: cut.start()] if cut else rest


def _says_nothing(description: str, name: str) -> bool:
    """True for an empty description and for one that only repeats the repo's name."""
    words = set(re.findall(r"[^\W_]+", description.lower()))
    name_parts = re.findall(r"[^\W_]+", name.lower())
    name_words = {*name_parts, "".join(name_parts)}  # "ToolSpace" and "tool-space"
    return not (words - name_words - FILLER_WORDS)


def _signal(reason: str) -> Signal:
    return Signal(kind="ai_focus", weight=0, reason=reason)
