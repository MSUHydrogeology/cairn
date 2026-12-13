! SPDX-License-Identifier: MIT
! Copyright (c) 2026 Anthony Kendall and the Cairn contributors
! Guards:
! - src/groundwater.f90::solve
! - src/groundwater.f90::positive
! - src/groundwater.f90::within_balance
! - src/groundwater.f90::fsum
! - cases/validation/two-zone.json
! - cases/validation/observations.csv
! Whole-file guard reasons:
! cases/validation/two-zone.json — document
! cases/validation/observations.csv — document
program test_validation
  use case_json
  use groundwater
  use cairn_test
  use setup_groundwater
  implicit none
  call cairn_plan('validation')
  call cairn_start(__FILE__)
  call validation()
  call cairn_finish()
contains
  subroutine validation()
    type(cj_case) :: model
    type(solution_t) :: sol
    character(:), allocatable :: message
    character(256) :: line, split
    real(dp) :: x, observed, sum_squares, rmse, difference
    integer :: unit, status, holdouts, i, cell, comma
    call cairn_begin('validation')
    if (load_case('validation/two-zone.json', model)) then
      call solve(model, sol, status, message)
      call cairn_check(status == GW_OK, 'the fitted case solves')
      open(newunit=unit, file=case_path('validation/observations.csv'), status='old', action='read')
      read(unit, '(A)') line
      call cairn_check(trim(line) == 'x_m,split,truth_head_m,noise_m,observed_head_m', 'the observation columns')
      sum_squares = 0.0_dp
      holdouts = 0
      do
        read(unit, '(A)', iostat=status) line
        if (status /= 0) exit
        comma = index(line, ',')
        read(line(1:comma - 1), *) x
        split = line(comma + 1:)
        split = split(1:index(split, ',') - 1)
        if (trim(split) /= 'holdout') cycle
        read(line(index(line, ',', back=.true.) + 1:), *) observed
        cell = 0
        do i = 1, int(model%cells)
          if (sol%x_m(i) == x) cell = i
        end do
        call cairn_check(cell > 0, 'a holdout location is a cell center')
        if (cell == 0) cycle
        difference = sol%heads(cell, head_index(sol, model%steps)) - observed
        sum_squares = sum_squares + difference**2
        holdouts = holdouts + 1
      end do
      close(unit)
      call cairn_check(holdouts == 6, 'six held-out locations')
      rmse = sqrt(sum_squares / real(max(holdouts, 1), dp))
      call cairn_check(rmse <= 0.125_dp, 'the held-out error is within the acceptance limit')
      call cairn_check(abs(rmse - 0.0524402658411_dp) <= 1.0e-9_dp, 'the held-out error matches the independent score')
      call balance(model, sol)
    else
      call cairn_check(.false., 'the fitted case loads')
    end if
    call cairn_end()
  end subroutine
end program
