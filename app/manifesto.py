"""The Builder's Manifesto, split into pages: /manifesto (the intro and an
index) and one page per chapter. Text moved verbatim from the main page.
Rendered by scripts/manifesto_pages.py."""

CHAPTERS = [
    dict(num="01", slug="who-i-am", label='Who I am', lead='The itch to build never went away.',
         body='''
<p class="mf-lead">The itch to build never went away.</p>
<p>I started as a developer, solving problems in code.</p>
<p>Then I led people: bigger teams, bigger problems, outcomes at scale. Every step took me further from the keyboard and closer to strategy and execution.</p>
<p>That was the job.</p>
<p>But I wasn&rsquo;t going to spend my weekends writing Excel macros and VBA. &#128516;</p>
<p>Then came AI. Then came Claude. And suddenly I could build again, without becoming a full-time developer again.</p>
<p class="mf-strong">So I&rsquo;m back.</p>
'''),
    dict(num="02", slug="what-im-building", label='What I&rsquo;m building', lead='Signal is my first experiment.',
         body='''
<p class="mf-lead">Signal is my first experiment.</p>
<p>It started with one question:</p>
<p class="mf-quote">What do I actually want to read?</p>
<p>Today, Signal gathers news from many sources and shows it through different lenses.<br><strong>That&rsquo;s Phase One.</strong></p>
<p>The goal is to turn that information, step by step, into intelligence:</p>
<ul class="mf-flow" aria-label="What happened to Why it matters to Who it affects to What to watch to What to do"><li><span class="step">What happened</span></li><li><span class="to" aria-hidden="true">&rarr;</span><span class="step">Why it matters</span></li><li><span class="to" aria-hidden="true">&rarr;</span><span class="step">Who it affects</span></li><li><span class="to" aria-hidden="true">&rarr;</span><span class="step">What to watch</span></li><li><span class="to" aria-hidden="true">&rarr;</span><span class="step">What to do</span></li></ul>
<p>Read, above all, for what it means for the people and businesses it touches, wherever they are.</p>
'''),
    dict(num="03", slug="where-i-am", label='Where I am', lead='Laying the foundations. Deliberately unfinished.',
         body='''
<p class="mf-lead">Laying the foundations. Deliberately unfinished.</p>
<p class="mf-words">Sources<span>.</span> Signals<span>.</span> Themes<span>.</span> Lenses<span>.</span> AI<span>.</span> Code<span>.</span></p>
<p>Testing ideas, breaking things, fixing them, and learning by building.</p>
<ul class="mf-plain">
    <li>No grand business plan.</li>
    <li>No startup pitch.</li>
    <li>Just a builder, building.</li>
</ul>
'''),
    dict(num="04", slug="whats-next", label='What&rsquo;s next', lead='You decide what matters to you. Signal finds the signals.',
         body='''
<p class="mf-lead">You decide what matters to you. Signal finds the signals.</p>
<p>The next version moves beyond aggregation:</p>
<ul class="mf-flow" aria-label="News to Context to Intelligence to Action"><li><span class="step">News</span></li><li><span class="to" aria-hidden="true">&rarr;</span><span class="step">Context</span></li><li><span class="to" aria-hidden="true">&rarr;</span><span class="step">Intelligence</span></li><li><span class="to" aria-hidden="true">&rarr;</span><span class="step">Action</span></li></ul>
<p>And Signal won&rsquo;t be the last experiment.</p>
'''),
]

CLOSE = '''<div class="mf-close">
            <p class="mf-mantra">Build. Learn. Iterate. Repeat.</p>
            <p class="mf-sign">Let&rsquo;s see where it goes.</p>
        </div>'''
