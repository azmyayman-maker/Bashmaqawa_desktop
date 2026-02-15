"""
Resource Scheduler using Google OR-Tools.
Optimizes worker-project assignments to minimize cost and maximize efficiency.
"""
from typing import List, Dict, Optional, Callable
from datetime import date, timedelta
import time

from .constraints import (
    WorkerConstraint, ProjectConstraint, SchedulingObjective,
    ScheduleEntry, ScheduleResult
)


class ResourceScheduler:
    """
    Constraint-programming based resource scheduler.
    Uses OR-Tools CP-SAT solver for optimal scheduling.
    """
    
    def __init__(self):
        self._ortools_available = False
        self._check_dependencies()
    
    def _check_dependencies(self):
        """Check if OR-Tools is available."""
        try:
            from ortools.sat.python import cp_model
            self._ortools_available = True
        except ImportError:
            print("[Scheduler] OR-Tools not installed. Run: pip install ortools")
    
    def optimize(
        self,
        workers: List[WorkerConstraint],
        projects: List[ProjectConstraint],
        start_date: date,
        end_date: date,
        objective: SchedulingObjective = None,
        time_limit_seconds: int = 30,
        on_progress: Callable[[str], None] = None
    ) -> ScheduleResult:
        """
        Find optimal worker-project assignments.
        
        Args:
            workers: List of workers with their constraints
            projects: List of projects with their requirements
            start_date: First day of scheduling horizon
            end_date: Last day of scheduling horizon
            objective: Optimization objective weights
            time_limit_seconds: Maximum solver time
            on_progress: Progress callback
            
        Returns:
            ScheduleResult with optimal assignments
        """
        if not self._ortools_available:
            return self._fallback_schedule(workers, projects, start_date, end_date)
        
        objective = objective or SchedulingObjective()
        
        if on_progress:
            on_progress("Initializing solver...")
        
        start_time = time.time()
        
        try:
            result = self._solve_with_ortools(
                workers, projects, start_date, end_date, objective, time_limit_seconds, on_progress
            )
            result.solve_time_seconds = time.time() - start_time
            return result
        except Exception as e:
            print(f"[Scheduler] Optimization failed: {e}")
            return ScheduleResult(
                success=False,
                message=f"Optimization failed: {str(e)}",
                solve_time_seconds=time.time() - start_time
            )
    
    def _solve_with_ortools(
        self,
        workers: List[WorkerConstraint],
        projects: List[ProjectConstraint],
        start_date: date,
        end_date: date,
        objective: SchedulingObjective,
        time_limit: int,
        on_progress: Callable
    ) -> ScheduleResult:
        """Solve using OR-Tools CP-SAT."""
        from ortools.sat.python import cp_model
        
        model = cp_model.CpModel()
        
        # Generate list of dates
        dates = []
        current = start_date
        while current <= end_date:
            dates.append(current)
            current += timedelta(days=1)
        
        horizon = len(dates)
        
        if on_progress:
            on_progress(f"Building model for {len(workers)} workers, {len(projects)} projects, {horizon} days...")
        
        # Decision variables: assign[w][p][d] = 1 if worker w works on project p on day d
        assign = {}
        for w in workers:
            for p in projects:
                for d_idx, d in enumerate(dates):
                    var_name = f'assign_w{w.worker_id}_p{p.project_id}_d{d_idx}'
                    assign[(w.worker_id, p.project_id, d_idx)] = model.NewBoolVar(var_name)
        
        # === CONSTRAINTS ===
        
        if on_progress:
            on_progress("Adding constraints...")
        
        # 1. Each worker works at most one project per day
        for w in workers:
            for d_idx in range(horizon):
                model.Add(
                    sum(assign[(w.worker_id, p.project_id, d_idx)] for p in projects) <= 1
                )
        
        # 2. Worker availability
        for w in workers:
            for d_idx, d in enumerate(dates):
                if not w.is_available(d):
                    for p in projects:
                        model.Add(assign[(w.worker_id, p.project_id, d_idx)] == 0)
        
        # 3. Worker-project exclusions
        for w in workers:
            for p in projects:
                if not w.can_work_on_project(p.project_id):
                    for d_idx in range(horizon):
                        model.Add(assign[(w.worker_id, p.project_id, d_idx)] == 0)
        
        # 4. Max days per week per worker
        for w in workers:
            for week_start in range(0, horizon, 7):
                week_end = min(week_start + 7, horizon)
                week_assignments = [
                    assign[(w.worker_id, p.project_id, d_idx)]
                    for p in projects
                    for d_idx in range(week_start, week_end)
                ]
                model.Add(sum(week_assignments) <= w.max_days_per_week)
        
        # 5. Project worker requirements (soft constraint with slack)
        understaffing_vars = []
        for p in projects:
            if not p.is_active:
                continue
            for d_idx in range(horizon):
                assigned_workers = sum(assign[(w.worker_id, p.project_id, d_idx)] for w in workers)
                
                # Minimum workers as hard constraint
                model.Add(assigned_workers >= p.min_workers)
                
                # Maximum workers as hard constraint
                model.Add(assigned_workers <= p.max_workers)
                
                # Understaffing slack for objective
                if p.required_workers > p.min_workers:
                    slack = model.NewIntVar(0, p.required_workers, f'slack_p{p.project_id}_d{d_idx}')
                    model.Add(slack >= p.required_workers - assigned_workers)
                    understaffing_vars.append((slack, p.priority))
        
        # === OBJECTIVE ===
        
        if on_progress:
            on_progress("Setting objective function...")
        
        # Minimize: cost - utilization * weight + understaffing penalty
        
        # Cost term: sum of daily rates for assigned workers
        cost_terms = []
        for w in workers:
            for p in projects:
                for d_idx in range(horizon):
                    cost_terms.append(
                        assign[(w.worker_id, p.project_id, d_idx)] * int(w.daily_rate)
                    )
        
        # Understaffing penalty
        penalty_terms = []
        for slack, priority in understaffing_vars:
            penalty_terms.append(slack * int(objective.understaffing_penalty * priority * 100))
        
        # Preference bonus (negative cost for preferred assignments)
        preference_terms = []
        for w in workers:
            for pid in w.preferred_projects:
                for p in projects:
                    if p.project_id == pid:
                        for d_idx in range(horizon):
                            preference_terms.append(
                                assign[(w.worker_id, p.project_id, d_idx)] * int(-50 * objective.respect_preferences)
                            )
        
        # Total objective (minimize)
        total_cost = sum(cost_terms) if cost_terms else 0
        total_penalty = sum(penalty_terms) if penalty_terms else 0
        total_preference = sum(preference_terms) if preference_terms else 0
        
        model.Minimize(total_cost + total_penalty + total_preference)
        
        # === SOLVE ===
        
        if on_progress:
            on_progress("Solving optimization problem...")
        
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = time_limit
        solver.parameters.num_search_workers = 4  # Parallel solving
        
        status = solver.Solve(model)
        
        # === EXTRACT SOLUTION ===
        
        if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
            schedule = []
            worker_map = {w.worker_id: w for w in workers}
            project_map = {p.project_id: p for p in projects}
            
            for w in workers:
                for p in projects:
                    for d_idx, d in enumerate(dates):
                        if solver.Value(assign[(w.worker_id, p.project_id, d_idx)]) == 1:
                            schedule.append(ScheduleEntry(
                                worker_id=w.worker_id,
                                project_id=p.project_id,
                                date=d,
                                hours=8,
                                worker_name=w.worker_name,
                                project_name=p.project_name
                            ))
            
            # Calculate metrics
            total_cost = sum(worker_map[e.worker_id].daily_rate for e in schedule)
            total_possible_days = len(workers) * horizon
            utilization = len(schedule) / total_possible_days if total_possible_days > 0 else 0
            
            # Worker assignment counts
            worker_assignments = {}
            for w in workers:
                count = len([e for e in schedule if e.worker_id == w.worker_id])
                worker_assignments[w.worker_id] = count
            
            # Project coverage
            project_coverage = {}
            for p in projects:
                days_covered = len(set(e.date for e in schedule if e.project_id == p.project_id))
                project_coverage[p.project_id] = days_covered
            
            return ScheduleResult(
                success=True,
                message="Optimal schedule found" if status == cp_model.OPTIMAL else "Feasible schedule found",
                schedule=schedule,
                total_cost=total_cost,
                utilization_rate=utilization,
                worker_assignments=worker_assignments,
                project_coverage=project_coverage
            )
        
        else:
            status_names = {
                cp_model.INFEASIBLE: "Infeasible",
                cp_model.MODEL_INVALID: "Model Invalid",
                cp_model.UNKNOWN: "Unknown (timeout?)"
            }
            return ScheduleResult(
                success=False,
                message=f"No solution found: {status_names.get(status, 'Unknown status')}"
            )
    
    def _fallback_schedule(
        self,
        workers: List[WorkerConstraint],
        projects: List[ProjectConstraint],
        start_date: date,
        end_date: date
    ) -> ScheduleResult:
        """
        Simple greedy fallback when OR-Tools is not available.
        Assigns workers round-robin to projects.
        """
        schedule = []
        current = start_date
        worker_idx = 0
        
        active_projects = [p for p in projects if p.is_active]
        if not active_projects or not workers:
            return ScheduleResult(
                success=False,
                message="No active projects or workers available"
            )
        
        while current <= end_date:
            for project in active_projects:
                assigned = 0
                for _ in range(project.required_workers):
                    # Find next available worker
                    attempts = 0
                    while attempts < len(workers):
                        worker = workers[worker_idx % len(workers)]
                        worker_idx += 1
                        attempts += 1
                        
                        if worker.is_available(current) and worker.can_work_on_project(project.project_id):
                            schedule.append(ScheduleEntry(
                                worker_id=worker.worker_id,
                                project_id=project.project_id,
                                date=current,
                                hours=8,
                                worker_name=worker.worker_name,
                                project_name=project.project_name
                            ))
                            assigned += 1
                            break
            
            current += timedelta(days=1)
        
        # Calculate metrics
        total_cost = sum(
            next((w.daily_rate for w in workers if w.worker_id == e.worker_id), 0)
            for e in schedule
        )
        
        return ScheduleResult(
            success=True,
            message="Fallback greedy schedule (OR-Tools not available)",
            schedule=schedule,
            total_cost=total_cost,
            utilization_rate=len(schedule) / (len(workers) * ((end_date - start_date).days + 1)) if workers else 0
        )
    
    def validate_schedule(
        self,
        schedule: List[ScheduleEntry],
        workers: List[WorkerConstraint],
        projects: List[ProjectConstraint]
    ) -> List[str]:
        """
        Validate a schedule against constraints.
        
        Returns:
            List of constraint violations (empty if valid)
        """
        violations = []
        worker_map = {w.worker_id: w for w in workers}
        project_map = {p.project_id: p for p in projects}
        
        # Check worker availability
        for entry in schedule:
            worker = worker_map.get(entry.worker_id)
            if worker and not worker.is_available(entry.date):
                violations.append(
                    f"Worker {worker.worker_name} not available on {entry.date}"
                )
        
        # Check for double-booking
        from collections import defaultdict
        worker_dates = defaultdict(set)
        for entry in schedule:
            key = (entry.worker_id, entry.date)
            if key in worker_dates:
                violations.append(
                    f"Worker {entry.worker_id} double-booked on {entry.date}"
                )
            worker_dates[key] = True
        
        return violations
