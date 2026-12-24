# Timer PSS model

File order matters. `F` is `timer_c/functions`.

Every build:

    timer_cfg_pkg/timer_cfg_<blocking|nonblocking>.pss   (exactly one)
    timer_regs_pkg.pss
    timer_types_pkg.pss
    timer_c.pss
    F/count_start.pss F/count_check.pss F/count_stop.pss F/expiry_clear.pss

Blocking build, additionally:

    F/notify_irq.pss F/wait_related_event.pss F/count_wait.pss F/count.pss
    timer_c/actions/count_a.pss
