"""Three made-up sample pages with pre-written results, so the app can be tried without an API key.

Nothing here comes from a model. Each example is written by hand, and tests/test_samples.py runs every quote and
number through the same checker that a real model answer goes through. The pages describe made-up places and products.
"""
from dataclasses import dataclass

from summarizer.answering.engine import verify_sections
from summarizer.models import AppError, Item, Result, Section
from summarizer.answering.presets import TONES

_STARTUP = """Lumen Notes: the notebook that files itself

Lumen Notes is a note-taking app for small teams. It sorts every note into the right project automatically, so nobody has to file anything by hand.

About us
Lumen Notes was founded in 2022. Today the company has 18 employees and is used by more than 4,000 teams in 31 countries.

Pricing
The Free plan includes 3 projects and up to 500 notes. The Team plan costs 8 dollars per user each month and adds unlimited projects, search across every note, and shared workspaces.

Security
Notes are encrypted in transit and at rest. You can export all of your data at any time as plain text files.

Try it
Every new team gets a free 14-day trial of the Team plan. No credit card is needed to start."""

_NEWS = """Harbor City opens its first tram line

Harbor City opened its first tram line on Monday, linking the central station with the university district. The line is 12 kilometres long and has 14 stops.

Officials said the tram can carry up to 220 passengers at a time and will run every 8 minutes during the day. A single ticket costs 2 euros and is valid for 90 minutes on trams and buses.

The project cost 310 million euros and took 4 years to build. The city paid for 60 percent of it, and the rest came from regional funds.

Some residents have complained about noise during construction. The mayor said the city will add sound barriers along two stretches of track next year, and that a survey of riders will be published after 6 months."""

_BLOG = """What I learned from baking bread for 100 days

Last January I decided to bake one loaf of bread every day for 100 days. I had never baked before, and my first loaf was so hard that my dog refused it.

The first lesson was patience. Good bread needs time, and my best loaves rested for 12 hours before they went into the oven. Rushing the dough never worked.

The second lesson was to measure everything. When I switched from cups to a kitchen scale, my loaves became far more consistent. I now weigh the flour, the water and even the salt.

By day 60 I was baking for friends, and by day 100 I had given away about 40 loaves. I spent roughly 150 dollars on flour and tools in total, which I think was worth it.

If you want to start, begin with a simple recipe that has only 4 ingredients: flour, water, salt and yeast."""


@dataclass(frozen=True)
class Sample:
    id: str
    label: str
    title: str
    text: str
    quotes: tuple[str, ...]
    wording: dict[str, tuple[str, ...]]  # personality -> one statement per quote

    @property
    def examples(self) -> dict[str, list[Section]]:
        return {
            tone: [Section("Summary", "grounded", [Item(text, quote) for text, quote in zip(texts, self.quotes)])]
            for tone, texts in self.wording.items()
        }


SAMPLES: dict[str, Sample] = {
    "startup": Sample(
        id="startup",
        label="Startup site",
        title="Lumen Notes",
        text=_STARTUP,
        quotes=(
            "sorts every note into the right project automatically",
            "used by more than 4,000 teams in 31 countries",
            "The Team plan costs 8 dollars per user each month",
            "No credit card is needed to start",
        ),
        wording={
            "professional": (
                "Lumen Notes is a note-taking app for small teams that files notes into projects automatically.",
                "More than 4,000 teams in 31 countries use it.",
                "The Team plan costs 8 dollars per user each month.",
                "New teams get a free 14-day trial with no credit card.",
            ),
            "friendly": (
                "Lumen Notes is a note app for small teams, and it files your notes into the right project for you.",
                "Lots of people already use it: more than 4,000 teams in 31 countries.",
                "The Team plan is just 8 dollars per user each month.",
                "You can try it free for 14 days, and no credit card is needed.",
            ),
            "snarky": (
                "Another note app, but this one files your notes so you do not have to.",
                "More than 4,000 teams in 31 countries apparently agree.",
                "The Team plan is 8 dollars per user each month, so not free, shockingly.",
                "A 14-day free trial with no credit card. Fine, that part is fair.",
            ),
            "eli5": (
                "Lumen Notes is a notebook for a team that puts each note in the right project all by itself.",
                "More than 4,000 teams in 31 countries use it.",
                "The Team plan costs 8 dollars for each person every month.",
                "You can try it for 14 days for free, and you do not need a credit card.",
            ),
        },
    ),
    "news": Sample(
        id="news",
        label="News article",
        title="Harbor City opens its first tram line",
        text=_NEWS,
        quotes=(
            "The line is 12 kilometres long and has 14 stops",
            "will run every 8 minutes during the day",
            "A single ticket costs 2 euros and is valid for 90 minutes",
            "The project cost 310 million euros and took 4 years to build",
        ),
        wording={
            "professional": (
                "The new tram line is 12 kilometres long and has 14 stops.",
                "Trams run every 8 minutes during the day.",
                "A single ticket costs 2 euros and is valid for 90 minutes.",
                "The project cost 310 million euros and took 4 years to build.",
            ),
            "friendly": (
                "Good news for commuters: the new tram line is 12 kilometres long and has 14 stops.",
                "You will not wait long, since trams come every 8 minutes during the day.",
                "A ticket is only 2 euros and works for 90 minutes.",
                "It took 4 years and 310 million euros to build.",
            ),
            "snarky": (
                "Harbor City finally has a tram: 12 kilometres and 14 stops.",
                "Trams come every 8 minutes during the day, so plan your life around that.",
                "A ticket costs 2 euros and lasts 90 minutes, so choose your errands wisely.",
                "The bill was 310 million euros over 4 years. Hope the tram is nice.",
            ),
            "eli5": (
                "The city made a new tram. The line is 12 kilometres long and has 14 stops.",
                "A tram comes every 8 minutes during the day.",
                "One ticket costs 2 euros and you can use it for 90 minutes.",
                "Building it took 4 years and cost 310 million euros.",
            ),
        },
    ),
    "blog": Sample(
        id="blog",
        label="Personal blog",
        title="What I learned from baking bread for 100 days",
        text=_BLOG,
        quotes=(
            "bake one loaf of bread every day for 100 days",
            "my best loaves rested for 12 hours before they went into the oven",
            "When I switched from cups to a kitchen scale, my loaves became far more consistent",
            "begin with a simple recipe that has only 4 ingredients",
        ),
        wording={
            "professional": (
                "The author baked one loaf of bread every day for 100 days.",
                "Patience mattered most: the best loaves rested for 12 hours before baking.",
                "Switching from cups to a kitchen scale made the loaves far more consistent.",
                "For beginners, the author suggests a simple recipe with only 4 ingredients.",
            ),
            "friendly": (
                "What a challenge: the author baked a loaf of bread every day for 100 days.",
                "The best loaves got a long rest of 12 hours before going into the oven.",
                "A kitchen scale made everything more consistent than using cups.",
                "A friendly tip: start with a simple recipe that has only 4 ingredients.",
            ),
            "snarky": (
                "The author baked a loaf every day for 100 days, because apparently one was not enough.",
                "The best loaves rested for 12 hours, which is more rest than most people get.",
                "Turns out measuring with a scale instead of cups made the loaves consistent.",
                "Beginners should start with a simple recipe with only 4 ingredients.",
            ),
            "eli5": (
                "A person baked one loaf of bread every day for 100 days.",
                "The best loaves had to rest for 12 hours before going in the oven.",
                "Using a kitchen scale instead of cups made the loaves come out the same more often.",
                "To start, use a simple recipe with only 4 ingredients.",
            ),
        },
    ),
}


def find_sample(text: str) -> str | None:
    """The id of the sample whose text this is, or None for anything else."""
    stripped = (text or "").strip()
    return next((sample.id for sample in SAMPLES.values() if sample.text.strip() == stripped), None)


def demo_result(sample_id: str, tone: str) -> Result:
    sample = SAMPLES.get(sample_id)
    if sample is None:
        raise AppError("choose a sample from the list")
    if tone not in TONES:
        raise AppError("choose a personality from the list")
    checked, confirmed, total = verify_sections(sample.examples[tone], sample.text)
    return Result(
        role="General (example)",
        source="Sample page",
        title=sample.title,
        sections=checked,
        confirmed=confirmed,
        total=total,
        truncated=False,
    )
