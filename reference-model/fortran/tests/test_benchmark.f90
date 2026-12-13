! SPDX-License-Identifier: MIT
! Copyright (c) 2026 Anthony Kendall and the Cairn contributors
! Guards:
! - benchmarks/benchmark.f90::benchmark_report
! - benchmarks/benchmark.f90::run_case
! - benchmarks/benchmark.f90::check
! - benchmarks/benchmark.f90::median
! - benchmarks/benchmark.f90::number
! - benchmarks/benchmark.f90::quoted
! - benchmarks/benchmark.f90::host
! - case-reader/case_json.f90::study_count
! - case-reader/case_json.f90::whole_number
! - src/groundwater.f90::solve
! - src/groundwater.f90::positive
! - src/groundwater.f90::within_balance
! - cases/benchmark.json
! Whole-file guard reasons:
! cases/benchmark.json — document
program test_benchmark
  use case_json
  use groundwater
  use benchmark
  use cairn_test
  use setup_groundwater
  implicit none
  ! The report fields SPEC.md lists, top level and per case.
  character(27), parameter :: FIELDS(21) = [character(27) :: 'hardware', 'os', 'runtime', 'source_revision', 'warmups', &
    'repetitions', 'cases', 'id', 'cells', 'steps', 'wall_seconds', 'median_seconds', 'min_seconds', 'max_seconds', &
    'phase_median_seconds', 'setup', 'balance', 'midpoint_left_head_m', 'stored_volume_m2', 'integrated_input_m2', &
    'max_balance_residual_m2_day']
  call cairn_plan('small_and_large_workloads')
  call cairn_start(__FILE__)
  call workloads()
  call cairn_finish()
contains
  ! True when the set of "name": keys in a JSON text is exactly FIELDS.
  logical function exact_fields(text)
    character(*), intent(in) :: text
    logical :: seen(size(FIELDS))
    integer :: i, start, next, k
    exact_fields = .false.
    seen = .false.
    i = 1
    do while (i <= len(text))
      if (text(i:i) /= '"') then
        i = i + 1
        cycle
      end if
      start = i + 1
      i = start
      do while (i <= len(text))
        if (text(i:i) == '"') exit
        if (text(i:i) == achar(92)) i = i + 1
        i = i + 1
      end do
      if (i > len(text)) return
      next = verify(text(i + 1:), ' ' // new_line('a')) + i
      if (next > i .and. text(next:next) == ':') then
        k = findloc(FIELDS, text(start:i - 1), 1)
        if (k == 0) return
        seen(k) = .true.
      end if
      i = i + 1
    end do
    exact_fields = all(seen)
  end function

  ! The number just after the first "key": at or after `from`, which moves past it; the most negative double when it is missing.
  real(dp) function value_after(text, from, key)
    character(*), intent(in) :: text, key
    integer, intent(inout) :: from
    integer :: at, last
    value_after = -huge(1.0_dp)
    at = index(text(from:), '"' // key // '": ')
    if (at == 0) return
    from = from + at - 1 + len(key) + 4
    last = scan(text(from:), ',}]' // new_line('a')) + from - 2
    read(text(from:last), *) value_after
  end function

  subroutine workloads()
    character(:), allocatable :: text, message
    real(dp), allocatable :: seconds(:)
    real(dp) :: low, middle, high
    integer :: repetitions, rows, at, first, last, i, k
    character(7), parameter :: PHASES(3) = [character(7) :: 'setup', 'steps', 'balance']
    character(8), parameter :: NAMED(3) = [character(8) :: 'hardware', 'os', 'runtime']
    call cairn_begin('small_and_large_workloads')
    call cairn_check(whole_number(case_path('benchmark.json'), 'repetitions', repetitions, message), 'the workload is read')
    call cairn_check(benchmark_report(case_path('benchmark.json'), 'test-revision', 'test-hardware', text, message), &
      'the benchmark runs: ' // message)
    call cairn_check(exact_fields(text), 'the report has exactly the SPEC.md fields')
    do i = 1, 3
      at = index(text, '"' // trim(NAMED(i)) // '": "')
      call cairn_check(at > 0 .and. text(at + len_trim(NAMED(i)) + 5:at + len_trim(NAMED(i)) + 5) /= '"', &
        'hardware, os and runtime are not empty')
    end do
    at = index(text, '"id": "bench-small"')
    call cairn_check(at > 0 .and. index(text, '"id": "bench-large"') > at, 'the workloads are small and large')
    rows = 0
    at = 1
    do
      first = index(text(at:), '"wall_seconds": [')
      if (first == 0) exit
      first = at + first - 1 + len('"wall_seconds": [')
      last = index(text(first:), ']') + first - 1
      rows = rows + 1
      allocate(seconds(count([(text(i:i) == ',', i = first, last)]) + 1))
      read(text(first:last - 1), *) seconds
      call cairn_check(size(seconds) == repetitions, 'one wall time per repetition')
      call cairn_check(all(seconds > 0.0_dp), 'positive wall times')
      at = last
      middle = value_after(text, at, 'median_seconds')
      low = value_after(text, at, 'min_seconds')
      high = value_after(text, at, 'max_seconds')
      call cairn_check(low == minval(seconds) .and. high == maxval(seconds), 'the range')
      call cairn_check(low <= middle .and. middle <= high, 'the median lies in the range')
      do k = 1, 3
        call cairn_check(value_after(text, at, trim(PHASES(k))) >= 0.0_dp, 'the phase medians are times')
      end do
      deallocate(seconds)
    end do
    call cairn_check(rows == 2, 'the benchmark reports two workloads')
    call cairn_end()
  end subroutine
end program
