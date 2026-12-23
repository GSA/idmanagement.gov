---

layout: page
collection: playbooks
title: ID Management Playbooks 
permalink: /playbooks/
sidenav: playbooks
sticky_sidenav: true

subnav:
#   - text: 
#     href: '#'

---

<hr>
<br>
<ul class="usa-card-group function-cards playbook-cards">
{% assign playbooks = site.data.playbooks | sort: "title" %}
{% for playbook in playbooks %}			
<li class="usa-card tablet:grid-col-6">
    <a class="usa-card__container function-card" href="{{ playbook.url | relative_url }}" target="_blank" rel="noopener" aria-labelledby="playbook-card-heading-{{ forloop.index }}">
        <div class="usa-card__media">
        <div class="usa-card__img">
                <img
                loading="lazy" decoding="async"
                src="{{site.baseurl}}{{playbook.header}}"
                alt="" />
        </div>
        </div>
        <div class="usa-card__body">
            <h3 class="usa-card__heading" id="playbook-card-heading-{{ forloop.index }}">{{playbook.title}}</h3>
            <p>{{playbook.description}}</p>
        </div>
        <div class="usa-card__footer">
            <span>Latest Update: {{playbook.pubdate}}</span>
            <span class="usa-tag">{{playbook.type}}</span>
        </div>
    </a>
</li>
{% endfor %}
</ul>
