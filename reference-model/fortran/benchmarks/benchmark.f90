! SPDX-License-Identifier: MIT
! Copyright (c) 2026 Anthony Kendall and the Cairn contributors
module benchmark
  use, intrinsic :: iso_c_binding, only: c_char, c_int, c_null_char
  use, intrinsic :: iso_fortran_env, only: compiler_version
  use case_json
  use groundwater
  implicit none
  private
  real(dp), parameter :: storage_reference = 0.0436176191392_dp
  character(*), parameter :: NL = new_line('a'), BACKSLASH = achar(92)

  interface
    integer(c_int) function c_uname(buffer) bind(C, name='uname')
      import :: c_char, c_int
      character(kind=c_char) :: buffer(*)
    end function
  end interface

  public :: benchmark_report
contains
  ! Check one solved workload against its reference; ok is false with a message when it fails. checked holds the
  ! midpoint-adjacent head, stored water, integrated input and largest residual.
  subroutine check(model, sol, checked, ok, message)
    type(cj_case), intent(in) :: model
    type(solution_t), intent(in) :: sol
    real(dp), intent(out) :: checked(4)
    logical, intent(out) :: ok
    character(:), allocatable, intent(out) :: message
    character(:), allocatable :: id
    real(dp) :: head_reference, head_limit, volume_limit, width
    integer :: column, k
    ok = .false.
    checked = 0.0_dp
    id = case_id(model)
    message = id // ' failed its reference head or volume tolerance'
    if (id == 'bench-small') then
      head_reference = 0.266529629940_dp; head_limit = 0.005_dp; volume_limit = 0.0004_dp
    else if (id == 'bench-large') then
      head_reference = 0.263696260131_dp; head_limit = 0.0015_dp; volume_limit = 0.00012_dp
    else
      message = id // ' has no reference'
      return
    end if
    column = head_index(sol, model%steps)
    width = model%length_m / real(model%cells, dp)
    do k = 1, int(model%steps)
      if (abs(sol%budget(6, k)) > 1.0e-9_dp * max(sum(abs(sol%budget(1:5, k))), 1.0_dp)) then
        message = id // ' failed the per-step balance tolerance'
        return
      end if
    end do
    checked(1) = sol%heads(model%cells / 2, column)
    checked(2) = model%storativity * width * sum(sol%heads(:, column) - model%initial_head_m)
    checked(3) = model%dt_day * sum(sol%budget(1, :) + sol%budget(2, :) + sol%budget(3, :) - sol%budget(4, :))
    checked(4) = maxval(abs(sol%budget(6, :)))
    ok = abs(checked(1) - head_reference) <= head_limit .and. abs(checked(2) - storage_reference) <= volume_limit &
      .and. abs(checked(3) - storage_reference) <= volume_limit
    if (ok) message = ''
  end subroutine

  ! The median of a few values (insertion sort).
  pure real(dp) function median(values)
    real(dp), intent(in) :: values(:)
    real(dp) :: sorted(size(values)), swap
    integer :: i, j, n
    n = size(values)
    sorted = values
    do i = 2, n
      do j = i, 2, -1
        if (sorted(j) < sorted(j - 1)) then
          swap = sorted(j); sorted(j) = sorted(j - 1); sorted(j - 1) = swap
        end if
      end do
    end do
    if (mod(n, 2) == 1) then
      median = sorted(n / 2 + 1)
    else
      median = (sorted(n / 2) + sorted(n / 2 + 1)) / 2.0_dp
    end if
  end function

  ! A JSON number that reads back to the same double.
  function number(value) result(text)
    real(dp), intent(in) :: value
    character(:), allocatable :: text
    character(32) :: buffer
    write(buffer, '(ES26.17E3)') value
    text = trim(adjustl(buffer))
  end function

  ! A JSON string.
  function quoted(text) result(out)
    character(*), intent(in) :: text
    character(:), allocatable :: out
    character(6) :: escape
    integer :: i
    out = '"'
    do i = 1, len(text)
      if (text(i:i) == '"' .or. text(i:i) == BACKSLASH) then
        out = out // BACKSLASH // text(i:i)
      else if (iachar(text(i:i)) < 32) then
        write(escape, '(A,Z4.4)') BACKSLASH // 'u', iachar(text(i:i))
        out = out // escape
      else
        out = out // text(i:i)
      end if
    end do
    out = out // '"'
  end function

  ! The operating system name and release and the machine architecture, from uname; empty when unavailable.
  subroutine host(os, machine)
    character(:), allocatable, intent(out) :: os, machine
    character(kind=c_char) :: buffer(8192)
    character(:), allocatable :: word
    integer :: i, field
    os = ''
    machine = ''
    buffer = c_null_char
    if (c_uname(buffer) /= 0) return
    field = 0
    word = ''
    do i = 1, size(buffer)
      if (buffer(i) /= c_null_char) then
        word = word // buffer(i)
      else if (len(word) > 0) then
        field = field + 1  ! the fields in order: system name, node name, release, version, machine
        if (field == 1) os = word
        if (field == 3) os = os // ' ' // word
        if (field == 5) machine = word
        word = ''
      end if
    end do
  end subroutine

  ! Solve and check every warm-up and timed run of one case and append its report object; false with a message on
  ! failure.
  logical function run_case(model, warmups, repetitions, text, message) result(ok)
    type(cj_case), intent(in) :: model
    integer, intent(in) :: warmups, repetitions
    character(:), allocatable, intent(inout) :: text
    character(:), allocatable, intent(out) :: message
    real(dp) :: seconds(repetitions), phases(3, repetitions), checked(4)
    integer(8) :: clock_start, clock_end, rate
    integer :: run, status, i
    ok = .false.
    do run = 1, warmups + repetitions
      block
        type(solution_t) :: sol  ! released at the end of the block, after its timer stopped
        call system_clock(clock_start, rate)
        call solve(model, sol, status, message)
        call system_clock(clock_end)
        if (status /= GW_OK) return
        call check(model, sol, checked, ok, message)
        if (.not. ok) return
        if (run > warmups) then
          seconds(run - warmups) = real(clock_end - clock_start, dp) / real(rate, dp)
          phases(:, run - warmups) = sol%phase_seconds
        end if
      end block
    end do
    text = text // '    {' // NL // '      "id": ' // quoted(case_id(model)) // ',' // NL // '      "cells": ' // &
      itoa(model%cells) // ',' // NL // '      "steps": ' // itoa(model%steps) // ',' // NL // '      "wall_seconds": ['
    do i = 1, repetitions
      if (i > 1) text = text // ', '
      text = text // number(seconds(i))
    end do
    text = text // '],' // NL // '      "median_seconds": ' // number(median(seconds)) // ',' // NL // &
      '      "min_seconds": ' // number(minval(seconds)) // ',' // NL // &
      '      "max_seconds": ' // number(maxval(seconds)) // ',' // NL // &
      '      "phase_median_seconds": {"setup": ' // number(median(phases(1, :))) // ', "steps": ' // &
      number(median(phases(2, :))) // ', "balance": ' // number(median(phases(3, :))) // '},' // NL // &
      '      "midpoint_left_head_m": ' // number(checked(1)) // ',' // NL // &
      '      "stored_volume_m2": ' // number(checked(2)) // ',' // NL // &
      '      "integrated_input_m2": ' // number(checked(3)) // ',' // NL // &
      '      "max_balance_residual_m2_day": ' // number(checked(4)) // NL // '    }'
    message = ''
  end function

  ! Time fresh in-memory solves of each workload case, check every run and return the SPEC.md report as JSON text.
  ! Promises:
  ! - benchmark_report solves and checks every warm-up and timed run of each workload case (the per-step budget, the
  !   head and two measures of stored water, outside the timed region) and returns false with a message when a check
  !   fails or the workload file is invalid.
  ! - It returns one JSON object with exactly the SPEC.md report fields: the hardware label (the machine architecture
  !   when none is given), the OS, the compiler as runtime, the revision, the schedule, and per case the wall time of
  !   every timed run, their median, minimum and maximum, the median time of each solver phase (setup, steps,
  !   balance) and the checked values of the last timed run.
  logical function benchmark_report(path, revision, hardware, report, message) result(ok)
    character(*), intent(in) :: path, revision, hardware
    character(:), allocatable, intent(out) :: report, message
    character(:), allocatable :: os, machine
    type(cj_case) :: model
    integer :: cases, warmups, repetitions, index
    ok = .false.
    report = ''
    cases = study_count(path, 'cases', message)
    if (cases < 0) return
    if (.not. whole_number(path, 'warmups', warmups, message)) return
    if (.not. whole_number(path, 'repetitions', repetitions, message)) return
    if (warmups < 0 .or. repetitions < 1) then
      message = 'the workload needs at least zero warm-ups and one repetition'
      return
    end if
    call host(os, machine)
    if (len(os) == 0) then
      message = 'the operating system name is unavailable'
      return
    end if
    if (len_trim(hardware) > 0) machine = trim(hardware)
    report = '{' // NL // '  "hardware": ' // quoted(machine) // ',' // NL // '  "os": ' // quoted(os) // ',' // NL // &
      '  "runtime": ' // quoted('Fortran ' // compiler_version()) // ',' // NL // &
      '  "source_revision": ' // quoted(revision) // ',' // NL // '  "warmups": ' // itoa(int(warmups, 8)) // ',' // NL // &
      '  "repetitions": ' // itoa(int(repetitions, 8)) // ',' // NL // '  "cases": [' // NL
    do index = 1, cases
      if (.not. load_case_file(path, 'cases', index - 1, model, message)) return
      if (.not. run_case(model, warmups, repetitions, report, message)) return
      if (index < cases) report = report // ','
      report = report // NL
    end do
    report = report // '  ]' // NL // '}'
    ok = .true.
  end function
end module
