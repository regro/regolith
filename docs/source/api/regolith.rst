:tocdepth: -1

regolith package
================

.. automodule:: regolith
    :members:
    :undoc-members:
    :show-inheritance:

Subpackages
-----------

.. toctree::
    :titlesonly:

    regolith.builders
    regolith.static
    regolith.templates
    regolith.helpers

Submodules
----------

regolith.fsclient module
^^^^^^^^^^^^^^^^^^^^^^^^

.. automodule:: regolith.fsclient
    :members:
    :undoc-members:
    :show-inheritance:

regolith.helper_connect_main module
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. automodule:: regolith.helper_connect_main
    :members:
    :undoc-members:
    :show-inheritance:

regolith.stylers module
^^^^^^^^^^^^^^^^^^^^^^^

.. automodule:: regolith.stylers
    :members:
    :undoc-members:
    :show-inheritance:

regolith.sorters module
^^^^^^^^^^^^^^^^^^^^^^^

.. automodule:: regolith.sorters
    :members:
    :undoc-members:
    :show-inheritance:

regolith.helper_gui_main module
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. automodule:: regolith.helper_gui_main
    :members:
    :undoc-members:
    :show-inheritance:

regolith.deploy module
^^^^^^^^^^^^^^^^^^^^^^

.. automodule:: regolith.deploy
    :members:
    :undoc-members:
    :show-inheritance:

regolith.grader module
^^^^^^^^^^^^^^^^^^^^^^

.. automodule:: regolith.grader
    :members:
    :undoc-members:
    :show-inheritance:

regolith.validators module
^^^^^^^^^^^^^^^^^^^^^^^^^^

.. automodule:: regolith.validators
    :members:
    :undoc-members:
    :show-inheritance:

regolith.runcontrol module
^^^^^^^^^^^^^^^^^^^^^^^^^^

.. automodule:: regolith.runcontrol
    :members:
    :undoc-members:
    :show-inheritance:

regolith.tools module
^^^^^^^^^^^^^^^^^^^^^

.. automodule:: regolith.tools
    :members:
    :undoc-members:
    :show-inheritance:

regolith.client_manager module
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. automodule:: regolith.client_manager
    :members:
    :undoc-members:
    :show-inheritance:

regolith.builder module
^^^^^^^^^^^^^^^^^^^^^^^

.. automodule:: regolith.builder
    :members:
    :undoc-members:
    :show-inheritance:

regolith.classlist module
^^^^^^^^^^^^^^^^^^^^^^^^^

.. automodule:: regolith.classlist
    :members:
    :undoc-members:
    :show-inheritance:

regolith.schemas module
^^^^^^^^^^^^^^^^^^^^^^^

.. automodule:: regolith.schemas
    :members:
    :undoc-members:
    :show-inheritance:

regolith.storage module
^^^^^^^^^^^^^^^^^^^^^^^

.. automodule:: regolith.storage
    :members:
    :undoc-members:
    :show-inheritance:

regolith.helper module
^^^^^^^^^^^^^^^^^^^^^^

.. automodule:: regolith.helper
    :members:
    :undoc-members:
    :show-inheritance:

regolith.emailer module
^^^^^^^^^^^^^^^^^^^^^^^

.. automodule:: regolith.emailer
    :members:
    :undoc-members:
    :show-inheritance:

regolith.app module
^^^^^^^^^^^^^^^^^^^

.. automodule:: regolith.app
    :members:
    :undoc-members:
    :show-inheritance:

regolith.dates module
^^^^^^^^^^^^^^^^^^^^^

``find_gaps_overlaps`` checks inclusive date ranges. With
``overlaps_ok=True``, a range covering all of January and a second
range covering January 5–7 still cover every day through January 31.
A following range starting on February 1 is contiguous. Starting on
February 2 leaves a gap.

``is_current`` and ``has_started`` require a start date.
``is_before`` and ``is_after`` require a specific day. When the
required date is missing, the ``TypeError`` identifies the missing
field and the document's ``_id``, if available.

.. automodule:: regolith.dates
    :members:
    :undoc-members:
    :show-inheritance:

regolith.broker module
^^^^^^^^^^^^^^^^^^^^^^

.. automodule:: regolith.broker
    :members:
    :undoc-members:
    :show-inheritance:

regolith.main module
^^^^^^^^^^^^^^^^^^^^

.. automodule:: regolith.main
    :members:
    :undoc-members:
    :show-inheritance:

regolith.chained_db module
^^^^^^^^^^^^^^^^^^^^^^^^^^

.. automodule:: regolith.chained_db
    :members:
    :undoc-members:
    :show-inheritance:

regolith.interact module
^^^^^^^^^^^^^^^^^^^^^^^^

.. automodule:: regolith.interact
    :members:
    :undoc-members:
    :show-inheritance:

regolith.commands module
^^^^^^^^^^^^^^^^^^^^^^^^

.. automodule:: regolith.commands
    :members:
    :undoc-members:
    :show-inheritance:

regolith.mongoclient module
^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. automodule:: regolith.mongoclient
    :members:
    :undoc-members:
    :show-inheritance:
