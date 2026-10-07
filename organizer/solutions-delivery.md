# Delivering Lab Solutions Without Handing Them Out Early

Each lab has a checkpoint solution so a participant who falls behind can keep
going. Nothing is built yet; this is the plan.

## Recommended: a locked solutions workspace

1. Create a Fabric workspace, `AMC Solutions`, on the same capacity.
2. Build the reference result for each lab in it:

   | Lab | Solution item |
   |---|---|
   | 1 | Notebook `Lab 1 - Explore Readmissions (solution)` |
   | 2 | Semantic model `Readmissions Model (solution)` |
   | 3 | Report `Readmissions Overview (solution)` |
   | 4 | Data Agent `Readmissions Agent (solution)` |

3. Create an Entra security group per lab, such as `amc-hack-lab2-solution`.
4. Grant each group access to **only that lab's item** (Viewer on the
   workspace item, plus Build on the semantic model and Read on the Gold data).
   Participants have no access to `AMC Solutions` until you add them.
5. When a lab time ends, add the participants (or let participants self-request
   through a facilitator) to that lab's group. They then **use the solution
   in place**: for example, they build their report on the solution model
   instead of copying it. Because items chain together, a participant who is
   behind in Lab 2 can still start Lab 3 on the solution model.

Using items in place avoids copy and export problems. Fabric does not copy every
item type reliably between workspaces.

## Alternatives

- **Git branch per lab:** keep each solution in a private branch and sync it
  into a participant's workspace when released. This works well but needs a
  Git credential per participant.
- **Published page with a download:** publish a solution page and zipped
  definitions at release time. Anyone with the link can read it, so it is
  suitable only if early access does not matter.

## What I recommend building first

The semantic model solution is the cleanest to author as files and the most
depended on (Labs 3 and 4 use it), so build it first and test the delivery path
with that item.
