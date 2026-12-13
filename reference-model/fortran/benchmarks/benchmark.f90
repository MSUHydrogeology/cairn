! SPDX-License-Identifier: MIT
! Copyright (c) 2026 Anthony Kendall and the Cairn contributors
module benchmark
  use case_json
  use groundwater
  implicit none
  private
  integer, parameter, public :: MAX_REPETITIONS = 16
  real(dp), parameter :: storage_reference = 0.0436176191392_dp

  type, public :: bench_row
    character(64) :: id = ''
    integer :: repetitions = 0
    real(dp) :: seconds(MAX_REPETITIONS) = 0.0_dp
    real(dp) :: min = 0.0_dp, median = 0.0_dp, max = 0.0_dp, head_m = 0.0_dp, stored_m2 = 0.0_dp, entered_m2 = 0.0_dp
    real(dp) :: residual = 0.0_dp
    real(dp) :: phase_median(3) = 0.0_dp   ! median wall seconds of setup, the time steps and the balance checks
  end type

  public :: run_benchmark
contains
  ! Check one solved workload against its reference; ok is false with a message when it fails.
  subroutine check(model, sol, row, ok, message)
    type(cj_case), intent(in) :: model
    type(solution_t), intent(in) :: sol
    type(bench_row), intent(inout) :: row
    logical, intent(out) :: ok
    character(:), allocatable, intent(out) :: message
    real(dp) :: head_reference, head_limit, volume_limit, width
    real(dp), allocatable :: net(:)
    integer :: column, k
    ok = .false.
    message = trim(row%id) // ' failed its reference head or volume tolerance'
    if (trim(row%id) == 'bench-small') then
      head_reference = 0.266529629940_dp; head_limit = 0.005_dp; volume_limit = 0.0004_dp
    else if (trim(row%id) == 'bench-large') then
      head_reference = 0.263696260131_dp; head_limit = 0.0015_dp; volume_limit = 0.00012_dp
    else
      message = trim(row%id) // ' has no reference'
      return
    end if
    column = head_index(sol, model%steps)
    width = model%length_m / real(model%cells, dp)
    net = sol%budget(1, :) + sol%budget(2, :) + sol%budget(3, :) - sol%budget(4, :)
    row%residual = maxval(abs(sol%budget(6, :)))
    do k = 1, int(model%steps)
      if (abs(sol%budget(6, k)) > 1.0e-9_dp * max(sum(abs(sol%budget(1:5, k))), 1.0_dp)) then
        message = trim(row%id) // ' failed the per-step balance tolerance'
        return
      end if
    end do
    row%head_m = sol%heads(model%cells / 2, column)
    row%stored_m2 = model%storativity * width * sum(sol%heads(:, column) - model%initial_head_m)
    row%entered_m2 = model%dt_day * sum(net)
    ok = abs(row%head_m - head_reference) <= head_limit .and. abs(row%stored_m2 - storage_reference) <= volume_limit &
      .and. abs(row%entered_m2 - storage_reference) <= volume_limit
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

  ! Time fresh in-memory solves of a workload's cases and check each result; count is -1 with a message on failure.
  ! Promises:
  ! - run_benchmark checks the per-step budget, the midpoint-adjacent head and two measures of stored water for each
  !   workload, outside the timed region.
  ! - It reports five wall times, their median and range and the median time of each solver phase (setup, steps,
  !   balance) per workload; the command line adds the runtime and the supplied host details.
  subroutine run_benchmark(path, rows, count, message)
    character(*), intent(in) :: path
    type(bench_row), intent(out) :: rows(:)
    integer, intent(out) :: count
    character(:), allocatable, intent(out) :: message
    type(cj_case) :: model
    type(solution_t) :: sol
    integer :: cases, warmups, repetitions, index, run, status
    integer(8) :: clock_start, clock_end, rate
    real(dp) :: phases(3, MAX_REPETITIONS)
    logical :: ok
    integer :: k
    count = -1
    cases = study_count(path, 'cases', message)
    if (cases < 0) return
    if (.not. whole_number(path, 'warmups', warmups, message)) return
    if (.not. whole_number(path, 'repetitions', repetitions, message)) return
    if (cases > size(rows) .or. warmups < 0 .or. repetitions < 1 .or. repetitions > MAX_REPETITIONS) then
      message = 'the workload has too many cases or repetitions'
      return
    end if
    do index = 1, cases
      if (.not. load_case_file(path, 'cases', index - 1, model, message)) return
      rows(index) = bench_row()
      rows(index)%id = case_id(model)
      rows(index)%repetitions = repetitions
      do run = 1, warmups + repetitions
        call system_clock(clock_start, rate)
        call solve(model, sol, status, message)
        call system_clock(clock_end)
        if (status /= GW_OK) return
        if (run > warmups) then
          rows(index)%seconds(run - warmups) = real(clock_end - clock_start, dp) / real(rate, dp)
          phases(:, run - warmups) = sol%phase_seconds
        end if
      end do
      call check(model, sol, rows(index), ok, message)
      if (.not. ok) return
      rows(index)%min = minval(rows(index)%seconds(1:repetitions))
      rows(index)%max = maxval(rows(index)%seconds(1:repetitions))
      rows(index)%median = median(rows(index)%seconds(1:repetitions))
      do k = 1, 3
        rows(index)%phase_median(k) = median(phases(k, 1:repetitions))
      end do
    end do
    count = cases
    message = ''
  end subroutine
end module
