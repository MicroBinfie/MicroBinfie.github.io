---
title: Episodes
layout: page
description: Every episode of the MicroBinfie podcast on microbial bioinformatics and public health, with a written overview of each and a link to listen on SoundCloud.
---

Every episode of the podcast, newest first. Each title opens a written overview of the
episode — who was on, what was discussed, timestamps you can jump to, and a link to
listen on SoundCloud. New episodes appear on
[SoundCloud](https://soundcloud.com/microbinfie/tracks) first.

{%- assign episodes = site.posts | where_exp: "post", "post.episode" %}
{%- assign by_year = episodes | group_by_exp: "post", "post.date | date: '%Y'" | sort: "name" | reverse %}

<div class="mb-episode-controls" hidden>
  <label for="mb-episode-search">Search all years
    <input id="mb-episode-search" type="search" placeholder="Title, topic, guest or episode number">
  </label>
  <label for="mb-episode-year">Browse by year
    <select id="mb-episode-year">
      {% for year in by_year %}<option value="{{ year.name }}">{{ year.name }}</option>{% endfor %}
    </select>
  </label>
</div>

<p id="mb-episode-status" role="status" hidden></p>

<div id="mb-episode-archive">
  {% for year in by_year %}
  <section class="mb-episode-year" data-year="{{ year.name }}" aria-labelledby="mb-year-{{ year.name }}">
    <h2 id="mb-year-{{ year.name }}" tabindex="-1">{{ year.name }}</h2>
    <ul>
      {% for post in year.items %}
      <li data-index="{{ post.episode | escape }} {{ post.guests | join: ' ' | escape }} {{ post.topics | join: ' ' | escape }}">
        <strong class="mb-episode-title"><a href="{{ post.url | relative_url }}">{{ post.title | escape }}</a></strong>
        <span class="mb-episode-date"> · <time datetime="{{ post.date | date: '%Y-%m-%d' }}">{{ post.date | date: "%-d %B %Y" }}</time></span>
        <p class="mb-episode-summary">{{ post.description | default: post.excerpt | strip_html | strip_newlines | escape }}</p>
        <a href="{{ post.link | escape }}">Listen on SoundCloud</a>
      </li>
      {% endfor %}
    </ul>
  </section>
  {% endfor %}
</div>

<nav class="mb-episode-pager" aria-label="Episode archive years" hidden>
  <button type="button" data-step="-1">Newer year</button>
  <button type="button" data-step="1">Older year</button>
</nav>

<script>
  (() => {
    const search = document.getElementById('mb-episode-search');
    const yearPicker = document.getElementById('mb-episode-year');
    const status = document.getElementById('mb-episode-status');
    const pager = document.querySelector('.mb-episode-pager');
    const newer = pager.querySelector('[data-step="-1"]');
    const older = pager.querySelector('[data-step="1"]');

    const normalize = (value) => value.normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '').toLowerCase()
      .replace(/[’']/g, '').replace(/[^\p{L}\p{N}]+/gu, ' ').trim();

    const years = [...document.querySelectorAll('.mb-episode-year')].map((section) => ({
      section,
      year: section.dataset.year,
      episodes: [...section.querySelectorAll('li')].map((episode) => ({
        episode,
        text: normalize([
          episode.dataset.index,
          episode.querySelector('.mb-episode-title').textContent,
          episode.querySelector('.mb-episode-summary').textContent
        ].join(' '))
      }))
    }));
    if (!years.length) return;

    function render() {
      const params = new URLSearchParams(location.search);
      const selected = years.findIndex(({ year }) => year === params.get('year'));
      const index = Math.max(0, selected);
      const query = params.get('q') || '';
      const terms = normalize(query).split(' ').filter(Boolean);
      let matches = 0;

      search.value = query;
      yearPicker.value = years[index].year;

      years.forEach(({ section, episodes }, position) => {
        if (!terms.length) {
          section.hidden = position !== index;
          episodes.forEach(({ episode }) => { episode.hidden = false; });
          return;
        }
        let count = 0;
        episodes.forEach(({ episode, text }) => {
          episode.hidden = !terms.every((term) => text.includes(term));
          count += Number(!episode.hidden);
        });
        section.hidden = count === 0;
        matches += count;
      });

      pager.hidden = terms.length > 0;
      newer.disabled = index === 0;
      older.disabled = index === years.length - 1;
      newer.textContent = index > 0 ? '← ' + years[index - 1].year : '← Newer year';
      older.textContent = index < years.length - 1 ? years[index + 1].year + ' →' : 'Older year →';

      if (!terms.length) {
        const count = years[index].episodes.length;
        status.textContent = count + (count === 1 ? ' episode in ' : ' episodes in ') + years[index].year;
      } else if (matches) {
        status.textContent = matches + (matches === 1 ? ' episode' : ' episodes') + ' found across all years';
      } else {
        status.textContent = 'No episodes found. Try a different title, topic, guest or episode number.';
      }
    }

    function showYear(year, focusHeading) {
      const url = new URL(location.href);
      url.searchParams.delete('q');
      if (year === years[0].year) url.searchParams.delete('year');
      else url.searchParams.set('year', year);
      history.pushState(null, '', url);
      render();
      if (focusHeading) document.getElementById('mb-year-' + year).focus();
    }

    yearPicker.addEventListener('change', () => showYear(yearPicker.value, false));
    pager.addEventListener('click', (event) => {
      const button = event.target.closest('[data-step]');
      if (!button) return;
      const index = years.findIndex(({ year }) => year === yearPicker.value);
      const target = years[index + Number(button.dataset.step)];
      if (target) showYear(target.year, true);
    });

    search.addEventListener('input', () => {
      const url = new URL(location.href);
      if (search.value) url.searchParams.set('q', search.value);
      else url.searchParams.delete('q');
      history.replaceState(null, '', url);
      render();
    });

    window.addEventListener('popstate', render);
    document.querySelector('.mb-episode-controls').hidden = false;
    status.hidden = false;
    render();
  })();
</script>
