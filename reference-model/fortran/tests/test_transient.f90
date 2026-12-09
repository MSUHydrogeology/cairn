! SPDX-License-Identifier: MIT
! Copyright (c) 2026 Anthony Kendall and the Cairn contributors
! Guards:
! - src/groundwater.f90
! - case-reader/case_json.c
! - case-reader/case_json.f90
! - cases/verification/refinement.json
! - setup_groundwater.f90
! Whole-file guard reasons:
! - The solve, the frozen study and the shared check helpers determine these errors.
program test_transient
  use case_json
  use groundwater
  use cairn_test
  use setup_groundwater
  implicit none
  real(dp), parameter :: pi = 3.14159265358979323846_dp
  call cairn_plan('space_4_8_16')
  call cairn_plan('time_4_8_16')
  call cairn_start(__FILE__)
  call space_4_8_16()
  call time_4_8_16()
  call cairn_finish()
contains
  real(dp) function exact(x)
    real(dp), intent(in) :: x
    real(dp) :: terms(16)
    integer :: k
    do k = 1, 16
      terms(k) = 2.0_dp * sin(k * pi * x) * exp(-(k * pi)**2 * 0.1_dp) / (k * pi)
    end do
    exact = 1.0_dp - x - fsum(terms)
  end function

  ! The largest head error of each trial of a study, coarse to fine, checked against the tabulated errors and ratios.
  subroutine study(name, expected, low, high, errors)
    character(*), intent(in) :: name
    real(dp), intent(in) :: expected(3), low, high
    real(dp), intent(out) :: errors(3)
    type(cj_case) :: model
    type(solution_t) :: sol
    character(:), allocatable :: message
    integer :: trial, status, i
    character(16) :: id
    errors = 0.0_dp
    do trial = 1, 3
      if (.not. load_study_case('verification/refinement.json', name, trial - 1, model)) then
        call cairn_check(.false., 'the study case loads')
        return
      end if
      write(id, '(A,A,I0)') name, '-', 2**(trial + 1)
      call cairn_check(case_id(model) == trim(id), 'the study case is the named trial')
      call cairn_check(abs(real(model%steps, dp) * model%dt_day - 0.1_dp) <= 1.0e-12_dp, 'the study ends at 0.1 day')
      call solve(model, sol, status, message)
      call cairn_check(status == GW_OK, 'the trial solves')
      if (status /= GW_OK) return
      errors(trial) = 0.0_dp
      do i = 1, int(model%cells)
        errors(trial) = max(errors(trial), abs(sol%heads(i, head_index(sol, model%steps)) - exact(sol%x_m(i))))
      end do
      call cairn_check(abs(errors(trial) - expected(trial)) <= 0.02_dp * expected(trial), 'the error is within 2% of its prediction')
      call balance(model, sol)
    end do
    do i = 1, 2
      call cairn_check(low <= errors(i) / errors(i + 1) .and. errors(i) / errors(i + 1) <= high, 'the ratio lies in its band')
    end do
  end subroutine

  subroutine space_4_8_16()
    real(dp) :: errors(3)
    call cairn_begin('space_4_8_16')
    call study('space', [0.0224828_dp, 0.00530547_dp, 0.00136912_dp], 3.5_dp, 4.6_dp, errors)
    call cairn_check(errors(3) > 0.001_dp, 'the finest spatial error is above round-off')
    call cairn_end()
  end subroutine

  subroutine time_4_8_16()
    real(dp) :: errors(3)
    call cairn_begin('time_4_8_16')
    call study('time', [0.0352781_dp, 0.0178109_dp, 0.00894935_dp], 1.8_dp, 2.2_dp, errors)
    call cairn_end()
  end subroutine
end program
