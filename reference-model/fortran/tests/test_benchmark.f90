! SPDX-License-Identifier: MIT
! Copyright (c) 2026 Anthony Kendall and the Cairn contributors
! Guards:
! - benchmarks/benchmark.f90::run_benchmark
! - benchmarks/benchmark.f90::check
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
  call cairn_plan('small_and_large_workloads')
  call cairn_start(__FILE__)
  call workloads()
  call cairn_finish()
contains
  subroutine workloads()
    type(bench_row) :: rows(4)
    character(:), allocatable :: message
    integer :: count, r, i
    call cairn_begin('small_and_large_workloads')
    call run_benchmark(case_path('benchmark.json'), rows, count, message)
    call cairn_check(count == 2, 'the benchmark reports two workloads')
    if (count == 2) then
      call cairn_check(trim(rows(1)%id) == 'bench-small' .and. trim(rows(2)%id) == 'bench-large', 'the workloads are small and large')
      do r = 1, 2
        call cairn_check(rows(r)%repetitions == 5, 'five timed repetitions')
        do i = 1, rows(r)%repetitions
          call cairn_check(rows(r)%seconds(i) > 0.0_dp, 'a positive wall time')
        end do
        call cairn_check(rows(r)%min == minval(rows(r)%seconds(1:5)) .and. rows(r)%max == maxval(rows(r)%seconds(1:5)), 'the range')
        call cairn_check(rows(r)%min <= rows(r)%median .and. rows(r)%median <= rows(r)%max, 'the median lies in the range')
        call cairn_check(all(rows(r)%phase_median >= 0.0_dp), 'the phase medians are times')
      end do
    end if
    call cairn_end()
  end subroutine
end program
