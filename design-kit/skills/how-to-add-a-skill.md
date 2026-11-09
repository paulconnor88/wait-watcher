# How to add a skill to Claude

A skill is a set of instructions Claude follows for a particular job. Each .skill file here is one skill:

- **leo-analyst** finds the story in a data file.
- **leo-infographic** draws it as a Wait Watcher slide. It contains the fonts and drawing code.
- **wait-watcher-data-check** checks the numbers and the wording before anything is published.

To add them (claude.ai, on a computer):

1. Download the three .skill files to your computer. Don't unzip them.
2. In Claude, open Settings and find the Skills section (under Capabilities). Menu names can change slightly
   between versions; if you can't see it, search Claude's help for "skills".
3. Make sure code execution and file creation is switched on. The skills need it to draw slides.
4. Choose "Upload skill" and pick one .skill file. Repeat for the other two.
5. Check all three are switched on in the list.

That's it. Claude uses a skill when your request matches what it's for, or when you name it ("use
leo-infographic"). If we update a skill, delete the old one and upload the new file.
