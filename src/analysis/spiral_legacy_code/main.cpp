/*
 * main.cpp
 *
 *  Created on: 2 марта 2017
 *      Author: vova
 */

#include<stdio.h>
#include<stdlib.h>
#include<math.h>
#include"mnk.h"

#define MAX_COUNT 1000000

void skipline(FILE *f)
{
	while(!feof(f))
	{
		if(fgetc(f)=='\n')
		{
			return;
		}
	}
}

double fun(double x, double *P, int m)
{
	double sum=0;
	for(int i=0;i<m;++i)
	{
		sum+=P[i]*pow(x,i);
	}
	return sum;
}

double gaussrand(double MO, double sko)
{
	double sum=0, x;

    for (int i=0;i<28;i++)
        sum+=1.0*rand()/RAND_MAX;
    x = (sqrt(2.0)*(sko)*(sum-14.))/2.11233 + MO;

    return x;
}

int main(int argc, char * argv[])
{
	if(argc<3)
	{
		printf("Invalid count arguments\n");
		return -1;
	}

	if(argc>5)
		{
			double minx=atof(argv[1]);
			double maxx=atof(argv[2]);
			double dx=atof(argv[3]);
			double sig= atof(argv[4]);
			int m=argc-5;

			fprintf(stderr,"m=%d\n",m);

			double *P=new double [m];
			for(int i=0;i<m;++i)
			{
				P[i]=atof(argv[i+5]);
				//fprintf(stderr,"%lf\t",P[i]);
			}
			//printf("\n");


			for(double x=minx;x<maxx;x+=dx)
			{
				for(int i=1;i<m;++i)
				{printf("%lf\t",pow(x,i));}
				printf("%lf\n",gaussrand(fun(x,P,m),sig));
			}


			delete []P;

			return 0;

		}
	if(argc>3 && argc<6)
		{

		char * filename=argv[1];
		int column = atoi(argv[2]);
		int degree= column;

		double sig_n=3;
		double sig_k=3;

		sig_n = atof(argv[3]);
		sig_k = atof(argv[4]);

		FILE *f=fopen(filename,"r");

		if(!f)
		{
			fprintf(stderr,"Can not open file %s\n",filename);
			return -1;
		}


		double ** data = new double *[MAX_COUNT];
		for(int i=0;i<MAX_COUNT;++i)
			data[i]=new double [degree];


		double *P=new double [degree];
		double *EP=new double [degree];


		int count=0;
		while(!feof(f))
		{
			for(int i=0;i<degree;++i)
			{
				if(fscanf(f,"%lf",&data[count][i])!=1)
				{
					skipline(f);
					break;
				}
			}
			count++;
		}

		/*
		for(int i=0;i<count;++i)
		{
			for(int j=0;j<column-1;++j)
			{
				printf("%lf\t",data[i][j]);
			}
			printf("%lf\n",data[i][column-1]);
		}
		*/

		fprintf(stderr,"load %d data\n",count);

		double sig=calc_mnk(data,count-1,P,EP,degree,sig_n,sig_k );


		for(int i=0;i<degree;++i)
		printf("%lf\t%lf\t",P[i],EP[i]);
		printf("%lf\n",sig);

		for(int i=0;i<MAX_COUNT;++i)
			delete [] data[i];

		delete [] data;

		delete [] P;
		delete [] EP;
		}
	return 0;
}
