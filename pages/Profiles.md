---
title:  Profiles
layout: page
lightbox: true
---

{% assign sortedPerson = site.data.profiles | sort: 'last' %}
<ul>
  {% for person in sortedPerson %}
  <!-- image of this profile will be at /assets/images/first_last.jpg -->
  {% assign imgPath = "/assets/images/" | append: person.first | append: "_" | append: person.last | append: ".jpg" | replace: " ", "" %}
  {% assign portrait = site.static_files | where: "path", imgPath | first %}
    <li>
      {{ person.title }} {{ person.first }} {{ person.last }}
      {% if portrait %}
      <br />
      <img src="{{ portrait.path | relative_url }}" alt="{{ person.first }} {{ person.last }}" />
      {% endif %}
    </li>
  {% endfor %}
</ul>

