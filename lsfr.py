myinput = [0, 0, 0, 1, 1, 0, 1, 0, 0]
mygate = [1, 0, 1, 0, 0, 0, 0, 1, 1]
myinput2 = [0,0,0,1,1,0,1,0,0]
mygate2 = [0,0,1,0,0,0,0,1,1]
def simulate(gates, xinput):
    currentstate = xinput.copy()
    
    counter = 0
    bitstream = []
    while currentstate != xinput or counter == 0:
        output = 0
        bitstream.append(currentstate[-1])
        for index, i in enumerate(gates):
            if i:
                output ^=currentstate[index]
        currentstate.pop()
        currentstate = [output] + currentstate
        counter+=1

    print(f"ran for {counter} cycles")
    print(bitstream)

simulate(mygate,myinput)
simulate(mygate2,myinput2)