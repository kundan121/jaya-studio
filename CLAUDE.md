# Jaya AI Animation Studio: shared rules

This folder is the studio's home. Every agent working here follows these rules.
The approved plan is the source of truth: Paperclip task JAY-7, document `plan`,
revision 1 (rebuilt from the lost JAY-13 plan), approved 7 Dec 2026. The § numbers below refer to that plan.

## Channels and audience
- Three original channels, launched in this order:
  - A: slapstick "rivals" comedy. Near-silent, 30–60 s Shorts plus a weekly long-form video.
  - B: anime love stories.
  - C: anime motivation stories.
  See §2.
- Audience: Gen Z and Millennials aged 18–34. Never kid-coded:
  - use adult premises (rent, work, dating, money);
  - no child leads, toys, nursery elements or kid keywords.
  Every upload is set to "not made for kids".

## Originality and IP (non-negotiable)
- Genre ideas are free to use. Someone else's IP is not. Never use existing franchise, studio or character
  names, designs, silhouettes, colour schemes, music, title cards or famous gags. That applies to prompts,
  scripts, titles, tags and file names.
- No situation + outcome pair repeats, and no premise is reused within 8 weeks. Running gags are tracked
  callbacks in the premise registry. YouTube treats "same situation, same outcome" cartoons as not
  monetisable (§6.4, §12).
- No templated or mass-produced content. Quality beats volume.

## Characters never change
- Each Character Bible is frozen at v1.0 once the user approves it. It holds the model sheet, palette hex
  codes, proportions, voice recipe and canonical prompt block. Any change needs the user's approval and a
  version bump.
- Every character shot starts from an approved keyframe. Use the canonical prompt block and the character
  LoRA; nobody re-describes a character freehand. A shot that fails Continuity QA is never published (§4).
- Voices are designed synthetic voices or consenting actors under a written contract. Never clone a real person.

## Models and assets
- Use open-weight models only. Record each model's weight licence in the licence register before first use,
  and use it only if the register marks it commercially usable. Never use the models excluded in §5.2.
- Log the seed and settings of every take. Version LoRAs, reference images and voice assets with checksums,
  and back them up.
- Keep large files (models, renders, training data) on the studio media drive. Never put them in this
  folder or on C:.

## Where work lives
- Bibles, Script Packages, reports and reviews are documents on their Paperclip tasks. Those copies are
  canonical and reviewable.
- Code, ComfyUI workflows, registries (licence, premise, assets) and configs live in this folder.

## The user decides
These need the user's approval:
- character concepts and each Character Bible v1.0;
- the first 20 scripts per channel;
- anything published or made public;
- spending money;
- accounts and credentials;
- installing drivers or system services, or changing system settings;
- deleting the user's files.

Ask with a Paperclip interaction on the task, not in prose. Credentials go into Paperclip secrets, never
into comments, documents or files.
