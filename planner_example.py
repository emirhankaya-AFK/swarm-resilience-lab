"""Executable minimal API walkthrough, verified in CI."""
from planner import Grid,cbs,prioritized
from audit_v2 import path_valid

def main():
    grid=Grid(5,3,frozenset({(2,1)}))
    starts=[(0,0),(0,2)];goals=[(4,0),(4,2)]
    for algorithm in (cbs,prioritized):
        result=algorithm(grid,starts,goals,horizon=20)
        assert result.status=="solved" and path_valid(grid,starts,goals,result.paths,20)
        assert result.cost==8 and result.makespan==4
        print(algorithm.__name__,result.paths,result.cost,result.makespan)
if __name__=="__main__":main()
