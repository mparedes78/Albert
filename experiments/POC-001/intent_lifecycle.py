"""In-memory, registry-driven request lifecycle; no model or agent I/O."""
from dataclasses import dataclass

from intent_contracts import Resolution


@dataclass(frozen=True)
class Offer:
    revision: int
    state: Resolution
    plan: object
    evidence: tuple
    deadline: float


class IntentLifecycle:
    def __init__(self, resolver):
        self.resolver=resolver
        self.revision=0
        self.draft=None
        self.offer=None

    def clear(self):
        self.revision+=1
        self.draft=None
        self.offer=None

    def revoke(self):
        self.revision+=1
        self.offer=None
        if self.draft is not None and self.draft.complete:
            self.draft=None

    def stage(self,state):
        self.clear()
        self.draft=None if state is None else self.resolver.resolve(state.intent,state.parameters)
        return self.draft

    def answer(self,text):
        self.revoke()
        if self.draft is None:
            raise ValueError("no pending draft")
        state=self.resolver.fill_next(self.draft,text)
        return self.stage(state)

    def correct(self,text):
        """Revoke first; parse a literal correction to an unambiguous slot."""
        previous=self.offer.state if self.offer else self.draft
        self.clear()
        if previous is None:
            raise ValueError("no request to correct")
        state=self.resolver.correct(previous,text)
        return self.stage(state)

    def propose(self,state,evidence,deadline,authorize):
        """An external policy must return the exact plan to show and execute."""
        state=self.stage(state)
        if state is None or not state.complete:
            return None
        evidence=tuple(evidence)
        plan=authorize(state,evidence)
        if plan is not None:
            self.offer=Offer(self.revision,state,plan,evidence,deadline)
        return plan

    def consume(self,evidence,now,authorize):
        """One-shot confirmation; revalidate the same state and evidence."""
        offer=self.offer
        revision=self.revision
        self.clear()
        if (offer is None or offer.revision!=revision or now>=offer.deadline
                or tuple(evidence)!=offer.evidence):
            return None
        if authorize(offer.state,offer.evidence)!=offer.plan:
            return None
        return offer.plan
