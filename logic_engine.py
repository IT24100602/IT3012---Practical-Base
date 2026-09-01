class KnowledgeBase:
    """Simple declarative knowledge base for storing facts and Horn-style rules."""

    def __init__(self):
        self.facts = set()
        self.rules = []

    def tell_fact(self, fact_string):
        """Store a unique fact as a string."""
        self.facts.add(fact_string)

    def tell_rule(self, premise_list, conclusion_string):
        """Store a Horn clause rule as (premises, conclusion)."""
        self.rules.append((list(premise_list), conclusion_string))

    def clear_facts(self):
        """Remove all stored facts."""
        self.facts.clear()

    def forward_chain(self):
        """Apply forward chaining until no new facts can be deduced."""
        new_facts_added = True

        while new_facts_added:
            new_facts_added = False

            for premises, conclusion in self.rules:
                if conclusion not in self.facts:
                    if all(premise in self.facts for premise in premises):
                        self.facts.add(conclusion)
                        new_facts_added = True


# Example usage:
if __name__ == "__main__":
    kb = KnowledgeBase()
    kb.tell_fact("TargetVisible")
    kb.tell_fact("TargetVisible")
    kb.tell_fact("IsClose")
    kb.tell_rule(["TargetVisible", "IsClose"], "MoveTowardTarget")
    kb.forward_chain()
    print(kb.facts)
    print(kb.rules)
