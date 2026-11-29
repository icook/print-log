"""Study registry: name -> function returning the Study, with any of its parameters changed by keyword."""

from . import cantilever, hammer_saddle, plier_holder, plier_holder2, plier_rack, tape_rail

STUDIES = {
    "cantilever": cantilever.study,
    "hammer-saddle": hammer_saddle.study,
    "plier-holder": plier_holder.study,
    "plier-holder-2": plier_holder2.study,
    "plier-holder-2-snap": plier_holder2.snap_study,
    "plier-rack": plier_rack.study,
    "plier-rack-prong": plier_rack.prong_study,
    "tape-rail": tape_rail.study,
    "tape-bar": tape_rail.bar_study,
}
