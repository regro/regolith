=============
Release notes
=============

.. current developments

0.11.0
=====

**Added:**

* The meals-log builder prints the date of the last entry and the total amount requested for each expense, which are needed when entering the log in Concur.
* A person's id in braces in a mission control task, ``{sbillinge}``, gives them the sentence before it as a todo when ``u-mcsync`` reads the document.
* Add a ``u_proposal`` helper to move a proposal through its statuses and update its dates, amount, title, call for proposals and notes. Setting the status to submitted or pending records today as the submitted date when there is none.
* Add the ``synergistic-activities`` builder, which writes the NSF synergistic activities document from up to five entries of a person, such as service, chosen by uuid with ``--kwargs uuid:<uuid>``; run without them it lists the entries to choose from
* The a_grant helper now gives each new grant a budget with one period per grant year, sharing the amount between them by their length, or taking an amount for each year with --annual-amounts.
* The u_grant helper can now change a grant's budget: --edit-budget opens the budget periods in your text editor, checks them when you save and lets you fix any problem; --budget-file reads them from a YAML file, for the helper GUI; and --annual-amounts makes one period per grant year with the amounts given.
consolidate-mission-control-news.
* Add the l_hiringplan helper to work out how many students and postdocs the grants can support. It tries every number of new students and postdocs up to --students-most and --postdocs-most against the grants' budgets, the appointments already made and the current group members, and suggests the most hires that the new funding expected keeps up with, month by month. New funding is pending proposals times --success-rate, plus --new-funding-per-year for proposals not yet written. Unspent months carry forward within a grant, and federal grants are assumed to get a one-year no-cost extension, used only when nothing else can pay. --plan shows any plan year by year.
* Add hiring_plan.py with the calculations behind l_hiringplan.
consolidate-mission-control-news.
consolidate-mission-control-news.
* The l_grants helper with --verbose now lists the details each grant is still missing, such as the award number or account.
* The l_grants helper with --verbose now prints each grant's _id under its alias, so it can be given to u_grant.
* The u_grant helper now finds a grant by its id or its alias, in any case, and lists the grants it might mean when given part of one or an alias two grants share.
* The u_grant budget editor now shows student_months, postdoc_months and ss_months in every budget period, as 0 when a period has none, so the months used for planning appointments can be filled in.
consolidate-mission-control-news.
* Add ``has_dates`` to ``dates.py`` to tell whether a document carries any date information, in ISO or legacy form.
consolidate-mission-control-news.
* A documentation page for mission control: the shape of a document, what a person types and what regolith types, the round trip through ``u-mcsync``, and the helpers.
* Add the u_grant helper to update a grant's award number, account, dates, amount, status and other details. Each detail is written to the database already holding it, and a new one goes to the public or private database.
* The a_grant helper now stores a grant's public details (title, amount, currency, award number, funder, team and dates) in the database marked public in regolithrc.json and the rest, such as the account and budget, in the database marked private. Choose other databases with --public-database and --private-database.
* insert_one and update_one take partial=True for a document that is one part of a record split across databases, so that a Mongo database checks its fields without requiring the fields stored in the other part.
* Add ``REGOLITH_LOG_LEVEL``.  Set it to ``DEBUG`` to see which collections a
command reads and which database each came from, which is the quickest way to
find out why a command is slow.
* Add the ``u_service_uuids`` helper, which gives a uuid to every ``people`` ``service`` entry that lacks one, for everyone or for the people named
* Add the u_appointments helper to plan and update a group member's appointments. Without options it prints their appointments from today with alerts; --edit opens them in your text editor with the gaps until their funded position ends filled quarter by quarter on future_grant; --file reads them from a YAML file, for the helper GUI. They are stored in the private database.
* Appointments can be paid by outside funding, such as a fellowship or a TA, with outside_funding in place of a grant, and with a loading so a quarter can be split between outside funding and a grant.
* Add appointments.py with the checks behind u_appointments: gaps, more than full time, appointments past a grant's end, grants running out of money, unknown grants, and positions with no end date.
* **Mission control**, a way of running a group from a document rather than a
form.  Each person has a markdown file they type into — their projects, the
goals of the period, the tasks of the week — and regolith reads it back into
the collections and writes it out again.  Nobody has to learn the command
line to use it, and nothing anybody types is lost to a build.
* ``regolith build mission-control`` writes a document per person, and one
for the projects nobody leads.  It writes for the people currently in the
group; ``--all`` writes for everybody, and ``--people`` names whoever
should be written whatever their standing.
* ``regolith helper mc-sync`` reads the documents back.  A line typed with
no id is given one, a line taken out marks its record dropped rather than
deleting it, and a document that has lost most of what it held, or that
has stopped looking like a mission control document at all, is left alone
and says why.
* ``regolith helper a-mcproject`` writes a project down in the moment it is
mentioned: a name is all that is required, and what nobody has said yet
says ``tbd``.  It seeds a goal and a task so the document has the headings
and numbering to type over.
* ``regolith helper u-mcproject`` sets any field of a project by id, for what
the document does not show — the grant, the principal investigator, the
status — and for changing the same field of several projects at once.
* ``regolith helper l-mcprojects`` and ``l-mcgoals`` replace ``l_projecta``
and ``l_milestones``.  ``--orphans`` lists the work nobody is doing:
projects with no lead, and projects led by somebody who has left.
* Three collections hold it: ``mc_projects``, ``mc_goals`` and ``mc_tasks``.
A goal belongs to a project, a task to a goal, and anything hanging off
neither is a todo, which is a separate thing and stays separate.
* Three runcontrol settings, all optional: ``mission_control_dir``, where the
documents are written; ``mission_control_periods``, what the periods of the
year are called and when each starts, semesters by default; and
``mission_control_keep_finished_days``, how long a finished project stays in
the document, a year by default.
consolidate-mission-control-news.
* Add an ``a_grant`` helper. With ``--from-proposal`` it seeds the grant from a funded proposal, copying its title, amount, currency, funder, call, dates (written as ISO dates even when the proposal used day, month and year), team, institution, person-months and scope, applies any overrides such as the actual ``--begin-date`` or awarded ``--amount``, links the grant to the proposal and marks the proposal accepted. Team members without an institution are looked up in people and contacts, and anything still missing is reported all at once before the grant is written.
* Add ``--submitted-date``, ``--status`` and ``--call-for-proposals`` options to the ``a_proposal`` helper.
* ``mission_control_week_start`` in ``regolithrc.json`` sets the day a mission control week starts on, so a group can run its weeks from Wednesday to Wednesday.
* Add the a_person helper to add a group member, with their position in the group and the date they are expected to leave, to the public database.
* Add the a_service helper to add a service entry to a person, by default yourself, in the public database or with --private in the private one. Each entry is given a uuid.
* Add the u_person helper to update a person: simple details as options, --end-date to set when their current position in the group ends, and --edit to change a list such as employment, education or service in your text editor, grouped by the database each part is stored in, so entries can be moved between public and private.
* Add the l_person helper to list what a person's record holds and where each part is stored, and with --field to show a list in full as u_person --edit shows it, with --since to show only recent entries.
* Add person_records.py with the shared code for finding and writing a person's record across databases.
consolidate-mission-control-news.
consolidate-mission-control-news.
consolidate-mission-control-news.
* Option -i (--index) for l_todo that lists only the tasks with the given indices.
* The u_appointments helper plans up to five years ahead by default, so a position with a placeholder end date far in the future does not fill decades of quarters. Plan further with --until.
* ``mission_control_also_build`` in the runcontrol names the people a group
writes a mission control document for besides its own members, so that
somebody who has graduated and is still collaborating keeps their document
without being marked active.
consolidate-mission-control-news.
consolidate-mission-control-news.
* Option -v (--verbose) for l_todo that prints the notes of each task.
* ``regolith build --all`` builds everything a target has rather than the part
of it that is current, for the builders that narrow by default.  It reads
the same way as ``--all`` on the listers.
* Add the l_proposals helper, which lists proposals by status and shows the grant seeded from each, so a funded proposal still waiting to become a grant is easy to spot.
* ``python -m regolith`` runs regolith.
consolidate-mission-control-news.
* Add an optional ``uuid`` to ``people`` ``service`` entries so builders can select individual entries
* Add an optional ``editorial_board`` to ``people`` ``service`` entries holding the journal, the person's role on the board, and the other board members and their roles
consolidate-mission-control-news.
consolidate-mission-control-news.
* ``helper-gui`` starts each run's output with the helper's name between dashes, so one run's output can be told from the next in the console. The command line is unchanged
* The CV and publication-list LaTeX templates load the ``chemformula`` package, so chemical formulas in titles typeset.

**Changed:**

* ``u-mcsync --database`` now also names the database those todos are written to.
consolidate-mission-control-news.
consolidate-mission-control-news.
* The ``recent-collabs`` builder fills table 5 of the NSF form from the editorial boards in ``people`` ``service`` entries, and once the forms are written exits listing every board member found in neither ``people`` nor ``contacts``
* List a task marked with ``--deadline`` only under Deadlines in ``l_todo``, ``f_todo`` and ``u_todo``, not also under its status.
* ``u-mcsync`` says a task rolled into another week in one short line, quoting only the start of the task
consolidate-mission-control-news.
consolidate-mission-control-news.
* Describe the ``begin_``/``end_``/``submitted_`` day, month and year fields of ``proposals`` and ``grants`` as legacy in the schema and point to ``begin_date``, ``end_date`` and ``submitted_date``; entries using them still validate and build.
* Date the ``dmref15`` proposal and ``SymPy-2.0`` grant exemplars with ISO dates.
* Helper targets can be typed with hyphens or with underscores, whichever way
they are listed, so ``regolith helper l-todo`` and ``regolith helper l_todo``
are the same command.  The mission control helpers are listed with hyphens.
* Sort keys in ``sorters.py``, the facilities, patents, licenses and awards filters in ``tools.py``, and the most-recent-organization lookup in ``coabuilder.py`` now read dates through ``get_dates``, so ISO ``begin_date``/``end_date``/``date`` values work everywhere the legacy ``begin_year``/``end_month`` style did. The legacy style still works.
consolidate-mission-control-news.
* A task copied from its week onto On-deck tasks in a mission control document, id and all, is now rolled on deck rather than refused, as a task copied into another week is rolled there.
* Speed up every command, most of all those that work with todos.  Starting up
no longer imports every builder and helper, and with them pandas, matplotlib
and pypdf, so a command pays only for the target it was asked for.  A
collection is read when it is first used rather than when the databases are
opened, only from the databases that hold it, and with a faster YAML reader
unless it is going to be written.  The todo helpers fetch the one person's
record they need by id, and write back only the task they changed, instead of
reading and rewriting the whole collection.  On a group database with todos on
MongoDB Atlas, adding a task went from 21 s to about 5 s, and listing,
updating and finishing one from about 9 s to under 4 s.
* Leave the database files untouched when a command only reads them.  Every
command used to rewrite every collection it had loaded on the way out, and a
git backed database was committed and pushed after a read.
* The makeappointments and l_currentappointments helpers now recognise appointments paid by outside funding.
* regolith reads and writes bibtex with bibtexparser 2, and the requirements
ask for it.  The bibtex files it writes are unchanged, to the character.
* The helper GUI is started with ``helper-gui`` rather than ``helper_gui``,
which is how the rest of the command line is spelled.  ``helper_gui`` still
works and says where it went.
* ``a_proposal`` now builds the proposal team from the PI and ``--authors`` (as co-PIs), using people's full names where they are in the people collection, instead of writing an empty placeholder team member.
* ``a_proposal`` leaves out dates that were not given instead of writing ``tbd``.
* ``a_proposal`` error messages now say how to fix the problem.
* Allow outreach as a service type, which the activity log builder already reports.
* ``mc_sync`` is now ``u-mcsync``.  It writes to the collections, so it is
named and grouped with the updaters.
* ``grants`` on a mission control project is a list of grant ids, as the adder has always written it, rather than a list or a bare string.  The period examples in the schema, the exemplars and ``l-mcgoals --help`` say ``2026fall``, as the default periods are written, rather than ``2026Q3``.
* The makeappointments helper now includes every grant still running on or after the projection date, not only grants with appointments, so a current grant no one is appointed on yet shows as unspent and is plotted.
* The makeappointments helper now plots only grants that end on or after the projection date, unless --verbose is given; before, grants that ended up to two years earlier were plotted too.
consolidate-mission-control-news.
* l_todo no longer prints the notes of each task unless -v is given.
* The mission control holding sections are ``## On-deck tasks`` and ``## Wishlist goals``. A task line is pasted down on deck, and a goal line to the wishlist, as they are, number and id and all; the id keeps it the same record, the number is not read, and a line typed there is of no goal or project until it is moved up and numbered. A line whose id is in two places is refused, so a thing is moved by cutting it. The old ``## On-deck`` and ``## Wishlist`` headings are still read, into the wishlist
* Mission control tasks are grouped under the date they are due by, headed ``## By Wed 2026-12-09``, rather than under the week they fall in. A heading's date can be changed by hand, with or without the day, and the tasks keep it. A new task is due by the first meeting day at least a week away, and a todo asked for in a task is due by the task's date.
* ``mission_control_week_start`` in ``regolithrc.json`` is now ``mission_control_meeting_day``. The old name is still read.
* ``helper_connect`` is now ``helper-connect``, and the profiling commands are
``profile-regolith`` and ``profile-helper-gui``.  ``helper_connect`` still
works and says where it went.
consolidate-mission-control-news.
* The a_grant helper now says when no proposal was given with --from-proposal, and lists the proposals that have not yet been turned into a grant.
* Every helper target is spelled with hyphens: ``regolith helper l-todo``,
``a-projectum``, ``u-milestone``.  The underscored spelling of any of them
still works, so no alias breaks.
* The helper GUI lists the helpers grouped by what they do and sorted within
each group: the listers first, then the adders, the finishers and the
updaters.

**Fixed:**

consolidate-mission-control-news.
* The helper GUI opens again.  An argument taking a name and a value labelled
its field with a tuple, which brought the window down before it appeared.
* Clear the example text left in the optional column of the NSF form tables filled by the ``recent-collabs`` builder
consolidate-mission-control-news.
* The CV and resume builders write the years of an employment or education entry dated with ``begin_date`` and ``end_date``, instead of ``present - present``
* regolith helper <helper> -h now shows that helper's options, instead of only the general help.
* Correct the grants ``end_date`` schema description, which said it was the start date.
consolidate-mission-control-news.
* An updater helper writes a record held by two databases to the one a chained read takes its fields from, the last listed, rather than the first; written to the first, the change was stored and never shown.
* Fix ``awards`` crashing on honors with a ``begin_year``, and ``filter_licenses`` crashing when no ``since`` date is given.
* updated to scikit-package 0.4.0 standards
* A mission control goal carried from an earlier period and finished in this one, which the build writes with two notes, reads back as itself on the next sync instead of becoming a new goal whose words hold the first note
consolidate-mission-control-news.
* The a_grant helper now marks the seeded proposal accepted in the database holding it, not in the first database.
* Fix ``f_todo`` and ``u_todo`` failing with ``OverflowError: math range error``
for a task due, or overdue, by more than about two years, and ``l_todo``
ordering such a task as the most urgent rather than the least.
* Fix listing the collections of a MongoDB database, and backing one up to the
filesystem, both of which raised ``AttributeError`` on pymongo 4.
* Fix ``deploy`` and ``store`` failing to report a failed ``git`` command,
raising ``AttributeError`` instead of the intended warning.
* The l_members helper with --verbose now shows each person's own current organization and position; before, everyone was shown with those of one person. It also reads the group from groupname in regolithrc.json instead of assuming the group bg.
* The makeappointments helper no longer assumes the group bg, and no longer stops when a group member's employment has no end date; the employment it read was never used.
* The makeappointments helper now checks from the projection date on. Before, it reported gaps, outdated and depleted appointments, and underspent grants from the beginning of time, whatever date was given.
* Find people for the publist builder by id, name or aka, as the cv builder does, and stop with a message naming anyone not found instead of silently building nothing.
* Include publications that list a person by their id in that person's publist, so the publist and cv list the same papers.
consolidate-mission-control-news.
* ``helper-gui.bat`` starts the GUI on Windows.  It ran ``python -m
helper_gui``, and there is no module of that name.
* ``a_proposal`` computes the end date from ``--duration`` in calendar months, so a 36 month grant beginning 2026-09-01 ends 2029-08-31 rather than a few days later.
* The test of ``l_todo -i`` with a missing index no longer expects the task notes that ``l_todo`` now prints only with ``-v``.
* A mission control line copied, id and all, to where a line is of another kind, such as a task copied under On-deck, is refused with a message naming the line and what to do, instead of bringing ``u-mcsync`` down
* A document ``u-mcsync`` falls over on is reported and skipped, and what the other documents said is still written, instead of every document's writes being lost after each was reported as written
* A mission control task numbered like a goal, such as ``2.2``, is refused with a message saying to give it three parts, instead of being stored under the project where no build could show it
consolidate-mission-control-news.
* ``u-mcproject`` names ``l-mcprojects`` with its hyphen when it cannot find a project.
* The makeappointments helper now finds a grant whatever case an appointment names its id or alias in, and lists appointments on grants it cannot find, grants with no budget or no dates, and grants whose budget does not span the grant, instead of stopping at the first.
consolidate-mission-control-news.
consolidate-mission-control-news.
* A mission control period typed in another case, such as ``2026Fall``, is the same period as ``2026fall``: the sync stores it spelled the group's way, and the builder and the goals lister read a stored one so, instead of it sorting as a later period and taking over the goals section
consolidate-mission-control-news.
* The u_appointments helper now finds the group when the groupname in regolithrc.json is one of the group's akas, such as "The Billinge Group", and not only its name. Before, it found no funded positions and filled no gaps.
consolidate-mission-control-news.
consolidate-mission-control-news.
consolidate-mission-control-news.
* ``l-talks`` run from the GUI no longer filters every talk against the year 1900: the year field can be left blank, and then talks of every year are listed
consolidate-mission-control-news.
consolidate-mission-control-news.
consolidate-mission-control-news.
* Somebody whose people record does not say whether they are active counts as
active, which is what the schema says the field defaults to.  They were
being treated as having left the group, so their projects were reported as
orphaned.
* The Windows launchers start something.  Every ``.bat`` ran ``python -m``
against its own file name, and none of those was an importable module, so
none of them worked.
* ``profile-regolith`` and ``profile-helper-gui`` profile what their names
say.  Both called ``main()`` without importing one, and neither had ever
run.
* Allow integer grant award numbers in schema validation and format them as text in the grants listing without changing the stored values.
* ``helper-gui`` comes up dark on Windows when Windows is set to dark.
wxWidgets draws dark windows there only for a program that asks for
them, and the GUI never asked.  Set ``WX_MSW_DARK_MODE`` to ``0`` to
keep it light or ``2`` to keep it dark.
consolidate-mission-control-news.
* ``u-mcproject`` and ``f-mcproject`` are registered as the updaters they are
rather than as listers, so they no longer appear among the listing helpers.
consolidate-mission-control-news.
consolidate-mission-control-news.
* Grants whose ISO dates differ from their proposal's year, month and day no longer crash the annual-activity and other grant-listing builders with an invalid date such as 31 April.
* The annual-activity builder lists a non-article with a DOI, such as a conference paper, once, so writing its bibliography no longer fails with a duplicate-key error.
consolidate-mission-control-news.
consolidate-mission-control-news.
consolidate-mission-control-news.
* The CV, resume, publist and annual-activity builders write their ``.bib``
file again.  bibtexparser 2 dropped the modules regolith writes bibtex with,
and the requirements did not pin a version, so a fresh install silently
produced documents with no bibliography.  A bibliography that cannot be
written now says so rather than going missing quietly.

**Removed:**

* Remove the unused co-editor lookup from ``employment`` entries with position ``editor`` in the ``recent-collabs`` builder
* old unused matrix and docs publish workflow files
* Remove the ``xonsh`` and ``rever`` dependencies.  Neither is needed to run
regolith, and importing ``xonsh`` alone accounted for about a third of the
time a command took to start.
* ``BuilderBase.bibdb`` and ``BuilderBase.bibwriter``, which nothing used.
* Remove the unused ``appraisalbuilder.py``, an early draft of the ``annual-activity`` builder that was never registered and could not be run.


0.10.1
=====

**Added:**

* ``--date`` option to the ``a_proprev`` helper, so tests can fix the date that the
document id is built from.  It follows the convention already used by
``a_proposal``, ``a_grppub_readlist``, ``u_milestone`` and ``l_progressreport``.
* ``doe_other`` and ``doe_appropriateness_data_management_plan`` fields to the
``proposalReviews`` schema, so that the prompts a_proprev now writes validate.
* ``a_expense`` and ``a_presentation`` now itemize breakfast, lunch, dinner and
incidentals for every day of a trip, from the begin date to the end date.  Each
amount is drawn uniformly from the mean rate for that meal plus or minus 20%, so
meals that were not taken or were paid for by someone else can simply be deleted.
* ``--no-meals`` option to ``a_expense`` and ``a_presentation``, which leaves the
meals off.  The meals are added by default.
* ``--seed`` option to ``a_expense`` and ``a_presentation``, which fixes the meal
amounts.  Used for testing.
* ``doe_appropriateness_data_management_plan`` and ``doe_other`` to the exemplar DOE
proposal review, so the new sections of the report are covered by the tests.
* ``meals-log`` builder, which fills the UCSB daily meals log with the meals left on
a travel expense.  ``regolith build meals-log`` builds the expenses of the
``default_user_id`` that have still to be submitted, ``--people <person>`` builds
for somebody else, and ``--kwargs _id:<id>`` builds one named expense whatever its
status and whoever its payee.  One form is written per expense that has meals on
it, and a trip longer than the 19 rows the form carries is written over as many
copies as it needs.
* ``ucsb-meals-log.pdf``, the empty form, to the templates folder.  It is a fillable
AcroForm, so the builder sets the field values rather than rendering a template,
and the form the university issued is passed through untouched.
* ``pypdf`` to the requirements, used to fill the form.

**Changed:**

* Update template for new DOE proposals with new DOE requirements
* The mean dinner rate is now 42.50 USD and incidentals 5.00 USD, down from 55.00 and
10.00.  The four means now sum to 84.50, which keeps a day inside the 92 USD limit
about nine times in ten.
* Database directory and file paths in ``tools.dbdirname``, ``tools.dbpathname``,
``fsclient.py``, ``mongoclient.py`` and ``database.xsh`` are now composed with
``pathlib.Path`` instead of ``os.path`` string joins.

**Fixed:**

* The expected ``a_proprev`` output is compared again.  It sat in
``tests/outputs/helper/proposalReviews.yml``, where the test never looked, so it
went stale and the helper had no output coverage.  Moved to
``tests/outputs/a_proprev/proposalReviews.yaml``, the name the test builds from the
helper name and the extension the helper writes, and refreshed to the current output.
* Stop ANSI colors being passed when Gooey is being invoked
* The proposal review report now prints the reviewer's answers on the data management
and sharing plan and their other comments.  ``a_proprev`` has been prompting for both
since the DOE prompt update, but ``propreport.txt`` never rendered them, so the
answers were collected and silently dropped.  Reviews written before those fields
existed are read with a default, and the NSF report is unchanged.
* The expected ``a_proprev`` output now carries the two DOE fields that were added to
the exemplar proposal review.  The fixture is a snapshot of the whole
``proposalReviews`` collection, so adding a field to any document in it changes the
file, and the two changes were written against a ``main`` that did not yet have the
other.
* ``OSError: [Errno 22] Invalid argument`` when dumping collections on Windows under
python 3.14.  A posix-style ``url`` or ``path`` in ``regolithrc.json`` was joined as a
string, producing a filename such as ``..\../rg-db-private/db\people.yml`` that mixes
``/`` and ``\`` separators.


0.10.0
=====

**Added:**

* article synopsis and professional summary added to grant-report citation list
* acknowledgement statement added to grant-report citation list
* ``l_talks`` lister, which shows each talk beside the presentations it was given at,
filtered by id, description, presenter or year.
* ``l_slides`` lister, which shows each deck of slides and how many slides it holds,
filtered by id, tag or the title of a slide it contains.
* 'prettier' and 'docformatter' added to .pre-commit-configs.yml
* PyPI/Github full-release nd conda-forge release checklist added.
* Add command line utility to Github Repos metadata extractor to build `releaselist`
* Add test output for releaselist.
* ``format_affiliation`` in ``tools.py``, which renders the affiliation returned by
``get_person_affiliation`` as one line of text in a full, short or institution style.
* ``--kwargs presentation:<id>`` and ``--kwargs talk:<id>`` on the presentation builder,
to build one presentation, or every presentation of one talk, rather than all of them.
* student response rate to annual activity columbia template
* Added Python 3.14 support
* ``get_person_affiliation`` tool returning a person's canonical name and affiliation as a flat dict, with ``missing_fields`` and the ``MISSING_INFO`` placeholder for unresolved information
* ``talks`` and ``slides`` schemas and exemplars, describing reusable talks assembled
from decks of slides, together with the ``SLIDE_TYPES`` allowed list.
* Add Github repository extractor
* Add software-exemplar in exemplar.json.
* article synopsis and professional summary added to grant-report citation list
* acknowledgement statement added to grant-report citation list
* subtitle added to schemas and exemplars
* Add `ReleaseListBuilder` functionality, filter criteria
* Ability to print a prior-support statement as part of the grant-report.
* ``presentation`` builder, which renders a beamer document for each presentation that
names a talk, gathering the slides from the decks the talk lists under its topics.
* ``question`` and ``answers`` fields on a slide, used by the cork slide types.

**Changed:**

* CV and resume now differentiates current and past projects.
* Better printing of results from prums in grant report builder
* a_presentation helper now adds new fields needed for new way of building talks
* Modified the prum adder so that by default it creates a less bloated prum
* Progress lister tweaked to be more easily readable
* The help of ``--kwargs`` now names the options each builder accepts, so that they can
be found from the command line.
* Brought up to latest scikit-package standards
* defaults for adding presentations is no-cal and no-repo.  These will be created if selected as --cal and --repo on the command line
* The presentation builder credits the authors of the presentation, falling back to the
authorlist of the talk, rather than reading the talk alone.

**Fixed:**

* spacing in names in citations in grant-reports
* ``l_talks`` and ``l_slides`` now say when the collection is empty, rather than telling
the reader to loosen filters they may not have set.
* errors introduced by auto linting that broke the eallowed validator in cerberus
* Repo structure modified to the new diffpy (cookiecutter) standard
* Formatting of reimbursed amounts in reimbursement lister
* Support ``scikit-package`` Level 5 standard (https://scikit-package.github.io/scikit-package/).
* Added presenter and talk_id to the presentations schema
* Tests no longer load an interactive matplotlib backend, so the suite passes
locally without setting ``MPLBACKEND=Agg`` by hand.
* Strip inputs of leading and trailing whitespace
* ``get_person_affiliation`` no longer takes an employment entry marked ``not_in_cv``,
such as an editorship held alongside a post, as a person's affiliation.
* The institute line of a talk no longer runs ``\small`` into the text of a single
affiliation, which made an undefined control sequence.
* spacing in names in citations in grant-reports
* Helpful error message when grant is not found in grant report builder
* Better formatting and ordering of finished todos when `--stati finished` is supplied
* The general key-value lister can now saerch for booleans when True or False are entered in the CLI.

**Removed:**

* Python 3.11 support


0.9.1
=====

**Fixed:**

* incorrectly named test for fs_to_mongo
* Rearrange Regolith package to new Billingegroup package standards
* all py files linted with black
* change name and then fix tests for function that formats awards and honors



0.9.0
=====

**Added:**

* new helper_connect app added that will connect the databases then return back a prompt to input helper commands for
  faster response
* funds_available to grants schema
* In annual activity, grants are automatically considered as projects unless specified otherwise

**Changed:**

* Grants lister helper now lists funding available when it is available
* exemplars moved to a json file
* lists of commands now imported from commands.py

**Fixed:**

* Open source title not printed when there are no OSS projects in activity builder
* gooey install moved to new pip.txt file in requirements since it doesn't install the correct version from conda-forge



v0.8.2
====================



v0.8.1
====================



v0.8.0
====================

**Added:**

* the option to specify a different database for the expense and presentation
  items when running a_presentation.
* scripts (profile_regolith and profile_helper_gui) that run regolith and helper_gui with the python cProfiler. Used for debugging and code development.
* universally unique IDs added to all tasks, and now listed by todo lister
* milestone lister now prints the uuids of the milestones
* additional tests for c+p, annual-activity and grant-report builders
* repo_info_complete in tools to check the existence of remote repositories before operating on them
 * token_info_complete in tools to check for the existence of the user's private API authentication token
 * create_repo in tools to create a repository in a given remote repository
 * functionality to presentation helper that creates a repo by calling on create_repo function in tools when no_talk_repo box is not checked
 * no_repo box/option added to presentation helper gui
* no_in_cv option for employment entries that they don't appear in cv's and resumes
* get_appointments() function
* effort reporting report shows each person's loadings by grant by month over a fixed period
* new functionality that allows general kwargs to be passed to builders from the command line
* Builder for building formal letters with To/From/Subject etc. fields
* presentation_url field to presentation in presentations
 * functionality to presentation adder to allow the presentation url to be added
* publist can be built specifying a facility where the measurements were made
* supplementary_info_urls field to citations and projecta
* u_milesone now x's out all the unfinished todo items when it "finishes" a milestone
* u_milestone uses "--milestone_uuid" option to select which milestone to update
* all milestones now have uuids
* Add the command "regolith --version" to print the version number.

**Changed:**

* default milestone added by a_projectum is now more useful. It duplicates the kickoff meeting
* added empty notes field and currency type USD to template expenses in
  a_expenses and a_presentation

* None
* Better debugging in get_dates() when date information is missing by printing the id of the offending document
* Order of tests in helper_tests so all the updaters are at the end
* grants lister prints in columns and is grouped by the unit that administers the grant
* amounts in attestations are limited to 2-sig-figs
* Order of CLI args in u_milestone for greater ease of use
* prum finisher now adds end-dates to all milestones.  If they have an end-date
   it leaves the date as is, otherwise it adds the prum end-date
* Abstract lister now outputs the meeting name and basic information about the meeting of the presentation
* Abstract lister now lists in date order
* grant report builder updated to run without needing to specify report
  beginning and ending dates.  Default dates are taken as being the start
  date of the grant and today's date if not specified at runtime.
* prum lister now lists paused projecta as well as current as default behavior.
   selecting --current gives just active prums
 * prum lister now appends the prum status even in non-verbose mode
* Template prum now has better advice for how to fill it when made by a_projectum
* reading list builder now builds reading lists from the citations database by
   using the tags field for each paper
 * tests of tex and html files now compare outputs line by line
   and ignore variables paths that have proven to be unstable
* Standardized CLI option names by replacing the underscore with a hyphen in the
   following: --end_date, --begin_-date, --submitted_date, --no_cal, --due_date,
   --group_members, --other_agencies, --months_academic, --months_summer,
   --assigned_to, --assigned_by, --loc_inst, --kv_filter, --return_fields,
   --helper_help, --school_aka, --school_name, --school-id, --dept_aka, --dept_name,
   --dept_id, --estimated_duration.
* Reformatted printing of todos to make the order clearer
* "--projectum_id" has been changed from a required arg to an optional arg
* u_milestone uses "--projectum_id" option to add a new milestone to a prum
* Updater helpers now only open the specified database, not all the databases in rc.databases.  If they don't find the collection in that database they will report a failure to update.

**Deprecated:**

* None


**Removed:**

* None
* todo lister no longer lists milestones from projecta.  this will be handled differently moving forward
* the u_milestone functionality that lists a prum's milestones has been removed
* "--index", "--verbose", and "--current" optional args have been removed

**Fixed:**

* load all collections bug introduced accidentally when working on mongo backend
* None
* monthly loadings now handles edge cases better
* broken error message for missing institution in dereference_institution function
* dereference_institutions will always return a department now
* fixed typo in postdoc advisee getter
 * date handling for end-dates of current students/postdocs
* updated to raw strings places where they should be to propagate escaped special
   characters, e.g., latex_safe
 * fixed formatting UserWarnings in makeappointments helper
* remove bug that wrong list item taken from calendar.daterange() was being
   used in l_currentappointments helper
* manuscript review new correctly prints freewrite field
* prum lister now correctly finds due_date
* bug in adder that builds reading lists from tags in citations making duplicate entries
* Changed how the reading-list builder fetches the references from Crossref so that it only fetches each needed reference once.
* xonsh input_hooks now explicitly has execer=None instead of blank parens to satisfy xonsh deprecation warning
* publist builder now produces bib files before filtering so we don't accidentally build a publist with an incomplete
  bib file


**Security:**

* None




v0.5.1
====================

**Added:**

* code to give more feedback to the user when the builder fails due to a database error
- regolith classlist can now read csv files in Columbia University format
 - classlist register now checks whether a given file actually exists
- merge_collections to tools.py.  merges two collections
- tests for manuscript review builder
* function for finding gaps and overlaps in lists of date-ranges
* utf8 support in all current latex builder templates
- function to dates that returns months as strings with leading zero where required
 - function to dates that returns days as strings with leading zero where required
* ability to build publists with specified date ranges and filtered by grant
 * tbd is now a valid month, returning 1 as an integer
 * begin and end day now allowed in employment and education

**Changed:**

* unsegregated expense can now tolerate "tbd".  This allows users to put a
   placeholder entry when the exact amount is not known, and then find it easily
   later.  Code flags all tbd entries at build time, but doesn't crash.
- removed remote.rc logic from database.xsh
- current and pending builder extended to build c+p from merged proposal and grants collections
 - added filter for cppflag so you can have current grants that don't appear in the current and pending form by setting cppflag to false in the db
- add needed_colls statement for quicker building
- moved has_started, has_finished and is_current to tools.py
* Load only dbs needed for builder, if builder declares which dbs it needs
* reimbursement builder requires a person to be specified on the command line
   to run due to the extreme slowness of openpyxl
- User supplied schemas now handles new keys in regolith validate.

**Fixed:**

* valueschema -> valuesrules in schema as valueschema deprecated in cerberus
- cpbuilder does name comparison on fuzzy-searched name for standardization
 - cpbuilder includes initials when it is a multi-pi grant
 - filter_grants in tools.py bug fixed that incorrectly reassigns team members
 - updated docstring on filter_grants to make it clearer
- fix indenting of the editor eyes only block
* import from collections.abc not collections
* months can now be expressed as ints or strings as per the schema
* fix bug introduced in Jinja2 v2.11 that doesn't recognize conditional text
   in the import
* bug so that needed_colls results in only selected collections to be opened
* publist will now build even if person email and employment are missing



v0.5.0
====================

**Added:**

* builders can now take --from and --to command-line args to specify date range
* added banner to groups schema, which is an image for website banner
None

* Google profile URL to people schema
* Research Focus Areas to people schema
* status to employment which will be selected from a list for sorting on the
  website
* filters in ``regolith.tools`` that return true if a given date is since or before or
   between other dates
* Add phone and address to CV and Resume if available
- builder for post-doc ad
- a builder for proposal reviews.  Currently tuned for doe-bes and nsf-dmr
- builder for writing referee reports on manuscripts
* Make bib for entire group
- contacts to schema.py, a lighter type of person

**Changed:**

- builder now takes grant from grant field in expense and not by recursing
   into project
 - if payee is direct_billed, builder will not build a reimbursement form
* ``all_documents`` now defaults to a deepcopy to prevent unintended mutation
* institutions schema to add street and make conditionals work better
* All months can now be integers or strings in the schemas
* Make a ``.bat`` file in scripts, which should help on windows
* now builds just accepted talks by default, not declined or pending
- proposals schema in schema.py to include fields for building current and
   pending report forms
* Use ``xonsh.lib.os.rmtree`` in ``conftest.py`` rather that building our own.
  The xonsh version is expected to do a better job on windows.

**Removed:**

None
 - MTN: removed unused block from fuzzy_logic
 - MTN: nicer handling of non-list objects in fuzzy_logic

**Fixed:**

- BUG: total amount now reproduces correctly in grants section
 - BUG: account numbers not showing up in built reimbursement form
* Made the example current grant go to 2025 rather than 2018
* FIX: tests to run on windows OS by removing
   removed directory paths
* Makes sure some URLs in CV builder are also latex safe.
* correct spacing after date when it is a single day event
* Don't want to use latex_safe when we need the latex formatting
* Cast to string on way into ``latex_safe``
- BUG: ints now handled the same as strings (appended) in fuzzy_logic
 - BUG: now passes gtx as a list to fuzzy_logic not as a generator



v0.4.0
====================

**Added:**

* Optional ``static_source`` key in the rc for the html build.


**Changed:**

* institution dereference is done by ``regolith.tools.dereference_institution`` function
* HTML pages dereference institutions
* ``person.html`` allows for authors or editors and hides publications in details
* ``root_index.html`` allows for banner to be speced in ``groups`` collection
* ``regolith.builders.CVBuilder`` now dereferences institutions/organizations
  for employers and education
* ``regolith.builders.CVBuilder`` deepcopies each person so we don't modify
  the records during dereference
* ``regolith.tools.latex_safe`` wraps URLs in ``\url{}``
* ``regolith.builders.basebuilder.LatexBuilderBase`` runs ``pdflatex`` last
  if running on windows, rather than ``latex`` then ``dvipdf``
* Order yaml collections by key before dump for deterministic changes in collection order (make git more sane)


**Fixed:**

* Properly handle authors and editors set in ``regolith.tools.filter_publications``
* ``regolith.tools.fuzzy_retrieval`` properly handles null values
* education and employment subschemas for people are now just lists
* ``regolith.builders.BuilderBase`` uses ``latex_safe`` from ``regolith.tools``
* wrap `dbdir` in `@()` so xonsh does the right thing




v0.3.1
====================

**Added:**

* Schema for expenses tracking
* builder for Columbia reimbursement forms


**Changed:**

* ``open`` uses explicit 'utf-8' bindings (for windows users)
* Allow education to be ongoing
* Allow begin and end years for service
* Make employment optional


**Fixed:**

* Build presentation PDFs when running in normal operation
* ``regolith.database.load_git_database`` checks branch gracefully
* ``regolith.tools.document_by_value`` doesn't splay address incorrectly




v0.3.0
====================

**Added:**

* option for fuzzy_retrieval to be case insensitive
* ``regolith.broker.Broker`` for interfacing with dbs and stores from python
* ``regolith.builders.figurebuilder`` for including files from the store in
  tex documents
* ``regolith.database.open_dbs`` to open the databases without closing
* ``validate`` takes in optional ``--collection`` kwarg to restrict
  validation to a single collection
* ORCID ID in people schema
* Added presentations schema and exemplar

* Added institutions schema and exemplar

* Added presentation list builder
* number_suffix function to tools, returns the suffice to turn numbers into adjectives
* Method to find all group members from a given group
* a stylers.py module
* a function that puts strings into sentence case but preserving capitalization
  of text in braces
* User configuration file handling for adding keys to the ``regolithrc.json``
  globally


**Changed:**

* added aka to groups schema
* Docs for collections fully auto generate (don't need to edit the index)

* ``zip`` and ``state`` only apply to ``USA`` institutions
* added group item in people schema
* ``KeyError`` for ``ChainDB`` now prints the offending key
None

* preslist now includes end-dates when meeting is longer than one day
* Builder for making presentation lists now builds lists for all group members
* Departments and schools in institutions are now dictionaries
* Preslist builder now puts titles in sentence case
* Use ``xonsh`` standard lib subprocess and os


**Fixed:**

* ``validate`` exits with error code 1 if there are bad records
* Preslist crash when institution had no department

* Departments and schools in institutions now use valueschema so they can have
  unknown keys but validated values




v0.2.0
====================

**Added:**

* ``CPBuilder`` for building current and pending support reports

* ``initials`` field to ``people`` document

* ``person_months_academic``, ``person_months_summer``, and ``scope`` to
  ``grant`` document

* ``fuzzy_retrieval`` tool for getting documents based off of multiple
  potential fields (eg. ``name`` and ``aka`` for searching people)
* Tests for the exemplars
* Group collection for tracking research group information

* ``document_by_value`` tool for getting a document by it's value

* ``bibtexparser`` to test deps
* Builder integration tests

* Option for not making PDFs during the build process
  (for PDF building builders)
* Added presentations schema and exemplar
* Second exemplars for ``grants`` and ``proposals``
* ``bootstrap_builders`` for generating the outputs to test the builders
  against
* publist tex file to tests


**Changed:**

* moved builders into ``builders`` folder
* ``group`` collection to ``groups`` collection
* Use the position sorter to enumerate the possible positions in the schema
* ``base.html`` and ``index.html`` for webpages are auto-generated (if not
  present)

* test against ``html`` in addition to other builders


**Fixed:**

* Pin to cerberus 1.1 in requirements. 1.2 causing testing problems.
* Fixed error that anded authors and editors
* Error in ``setup.py`` which caused builders to not be found

* Error in ``BaseBuilder`` which caused it to look in the wrong spot for
  templates
* Fixed bug in grad builder when the total weight is zero.
* Actually use ``ChainedDB`` when working with the DBs

* Error in ``ChainedDB`` which caused bad keys to return with ``None``




v0.1.11
====================

**Fixed:**

* Local DBs were not being loaded properly




v0.1.10
====================

**Added:**

* Regolith commands can run using a local db rather than a remote
* ``LatexBuilderBase`` a base class for building latex documents
* Users can override keys in each collection's schema via the RC
* Command for validating the combined database ``regolith validate``


**Changed:**

* ``CVBuilder`` and ``ResumeBuilder`` builders now inherit from ``LatexBuilderBase``


**Fixed:**

* Use get syntax with ``filter_publications`` in case author not in dict
* If a collection is not in the schema it is auto valid




v0.1.9
====================

**Fixed:**

* ``all_documents`` now returns the values of an empty dict if the collection
  doesn't exist




v0.1.8
====================

**Added:**

* Database clients now merge collections across databases so records across
  public and private databases can be put together. This is in
  ``client.chained_db``.

* Blacklist for db files (eg. ``travis.yml``) the default (if no blacklist is
  specified in the ``rc`` is to blacklist ``['.travis.yml', '.travis.yaml']``
* Schemas and exemplars for the collections.
  Database entries are checked against the schema, making sure that all the
  required fields are filled and the values are the same type(s) listed in the
  schema. The schema also includes descriptions of the data to be included.
  The exemplars are examples which have all the specified fields and are
  used to check the validation.
* Docs auto generate for collections (if they were documented in the schema).


**Changed:**

* ``all_docs_from_collection`` use the ``chained_db`` to pull from all dbs at
  once. This is a breaking API change for ``rc.client.all_documents``
* App now validates incoming data against schema


**Deprecated:**

* Mongo database support is being deprecated (no ``chained_db`` support)


**Fixed:**

* Properly implemented the classlist ``replace`` operation.
* Fixed issue with classlist insertions using Mongo-style API
  (deprecated).
* Properly filter on course ids when emailing.
* ``fsclient`` dbs explicitly load 'utf-8' files, which fixes an issue on
  Windows




v0.1.7
====================

**Added:**

* ``BuilderBase`` Class for builders
* Logo to docs
* Filesystem-based client may now read from YAML files, in addition to JSON.
  Each collection can be in either JSON or YAML.


**Changed:**

* Refactored builders to use base class


**Fixed:**

* Fixed issue with CV builder not filtering grants properly.
* Fixed bug with ``super`` not being called in the HTML builder.




v0.1.6
====================

**Added:**

* Use Rever's whitespace parsing
* Fix template news




v0.1.5
====================

**Added:**

* Rever release tool
* Interactive session support
* run better release




v0.1.4
====================

**Added:**

* ``collabs`` field in db for collaborators
* ``active`` field in db for current collaborators/group members


**Changed:**

* People page only shows current members, former members on Former Members page
