class ResidentMemory:
    def __init__(self, repo, sim):
        self.repo = repo
        self.sim = sim
        repo.seed_corpus()
        for owner, neighbors in sim.world.social.items():
            if neighbors:
                repo.add(
                    owner=owner,
                    layer="relation",
                    event=f"initial:{owner}",
                    source="configuration",
                    created=0,
                    available=0,
                    received=0,
                    title="Relations initiales",
                    text=" ".join(sorted(neighbors)),
                    reliability=1,
                )

    def receive(self, event):
        owner = event.agent_id
        tick = event.tick
        source = event.payload["source"]
        trust = self.sim.world.residents[owner].trust
        claim = event.payload.get("claim")
        if claim == "puits":
            trust = min(trust, 0.35)
        text = {
            "puits": "Rumeur sur le puits",
            "contact_rapproche": "Bulletin sur les contacts rapprochés",
        }.get(claim, "Annonce du conseil sur l'aide aux commerces")
        title = text
        if event.payload.get("text"):
            sender = str(event.payload.get("sender", "quelqu'un")).replace("_", " ")
            title = f"Message de {sender}"
            text = str(event.payload["text"])
        event_id = f"reception:{tick}:{owner}:{source}"
        for layer in ("travail", "episode"):
            self.repo.add(
                owner=owner,
                layer=layer,
                event=event_id,
                source=source,
                created=tick,
                available=tick,
                received=tick,
                title=title,
                text=text,
                reliability=trust,
            )

        return event_id

    def summarize(self, tick):
        if tick == 0 or tick % 24:
            return
        for owner in self.sim.world.residents:
            rows = [
                r
                for r in self.repo.visible(owner, tick, ("episode",))
                if tick - 24 <= r["received_sim_at"] < tick
            ]
            if rows:
                ids = [r["source_event_id"] for r in rows]
                self.repo.add(
                    owner=owner,
                    layer="synthese",
                    event=f"synthese:{owner}:{tick}",
                    source="synthese quotidienne",
                    created=tick,
                    available=tick,
                    received=tick,
                    title="Bilan des messages reçus",
                    text=" / ".join(dict.fromkeys(r["text"] for r in rows)),
                    reliability=min(r["reliability"] for r in rows),
                    provenance=ids,
                )

    def recall(self, resident):
        if resident.profile == "sceptique":
            return None
        tick = self.sim.clock.tick
        hits = self.repo.search(
            resident.id,
            "bulletin contacts rapprochés",
            through_tick=tick,
            layers=("episode",),
        )
        for hit in hits:
            if (
                tick - hit["received_sim_at"] >= 48
                and hit["reliability"] >= 0.5
                and hit["title"] == "Bulletin sur les contacts rapprochés"
            ):
                return (
                    "reduire",
                    f"Rappel du bulletin reçu à {hit['received_sim_at']} h ({hit['source_event_id']}).",
                )
        return None

    def inspect(self, owner, tick):
        rows = self.repo.visible(owner, tick, ("episode", "synthese"))
        return [self.repo.public(row) for row in rows[:4]]
